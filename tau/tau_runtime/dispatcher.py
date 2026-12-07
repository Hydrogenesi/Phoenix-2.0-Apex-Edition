"""TAU command dispatcher.

``TauRuntime`` holds a ``TauState`` and executes the 20 TAU commands against it.
Every command is all-or-nothing: the new state is checked first and is only
kept if it passes, otherwise the command is ``FAILED`` and the state is left as
it was. Responses use the ``ExecuteCommandResponse`` shape from the state
schema and the OpenAPI file: ``status`` (SUCCESS | FAILED), ``state_delta``,
``diagnostics``.

What a command does here is limited to what the schema says:

* A write command sets only its primary variables (command-to-state table),
  with the values given in ``payload``. The runtime does not compute values.
  LOAD_INVARIANTS also accepts ``invariants`` (Ω Σ Φ objects), because the
  schema lists it as the command that references them.
* CHECK_NUCLEUS, CHECK_GEOMETRY and CHECK_BOUNDARY read their variables and
  change nothing.
* Commands in the Command Dependency Graph run only after their predecessor
  has succeeded once (``enforce_flow=True``). The five commands outside the
  graph can run at any time.
* ROUTE_SIGNAL first checks rule C2 (field_cohesion > 0.9 before signal routing).
* After every write, the new state must pass the JSON Schema and the rules for
  the runtime's context (default ``nominal``: C1, C3, C4, C5).
* An engaged override (Core Lockdown, Apex Freeze, Harmonic Dampening, Shell
  HardSeal) refuses write commands on its layer until it is released; checks,
  diagnostics and other layers keep running (Conductor's decision 2026-12-07).
* The starting state must already pass the schema and the context's rules,
  because every later write is held to the same rules.
* The Cold Fold is the root beneath TUA: INIT_CORE is refused until a Cold
  Fold run (``ColdFoldRoot``) shows that the fold has formed.
* One runtime can be shared between threads: commands, overrides, diagnostics
  and snapshots each run under one lock.
"""
from __future__ import annotations

import copy
import datetime as _dt
import threading
from typing import Any, Mapping

from jsonschema import Draft202012Validator

from .cold_fold import HANDOFF_FIELDS, ColdFoldRoot
from .spec import load_spec, load_state_schema
from .state import TauState
from .validator import CONTEXTS, RULES, is_date_time as _is_date_time

SUCCESS, FAILED = "SUCCESS", "FAILED"
# 2 adds the Cold Fold run. Version 1 snapshots still load if no gated command ran.
# 3: the Cold Fold record carries echo_at_fold and band_at_fold
# 4: echo is taken after the dynamo spins (adds dynamo_step, echo_after_dynamo)
SNAPSHOT_VERSION = 4


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def diagnose(state: TauState, context: str = "all", engaged_overrides=()) -> list[dict]:
    """One result per diagnostic (Core, Apex, Harmonic, Shell Check).

    The diagnostic table gives no inputs or thresholds, so each check reports
    the C-rules bound to it in ``tau_schema.yaml`` (Conductor's decision
    2026-12-07: diagnostic <-> layer <-> C-rule), with the table's corrective
    command and override. Rules listed under ``unbound_rules`` (C5) belong to
    no diagnostic; they are reported by ``TauState.validate``.
    """
    spec = load_spec()
    broken = set(state.rule_violations(context)) if not state.schema_errors() else set()
    out = []
    for d in spec.diagnostics:
        rules = list(d.rules)
        violated = sorted(set(rules) & broken)
        out.append({"name": d.name, "layer": d.layer, "corrective_command": d.corrective_command,
                    "override": d.escalation_override,
                    "inputs": None, "thresholds": None, "rules": rules, "violated": violated,
                    "status": "VIOLATION" if violated else "OK",
                    "override_engaged": d.escalation_override in set(engaged_overrides)})
    return out


class TauRuntime:
    def __init__(self, state: TauState | Mapping[str, Any], *, context: str = "nominal",
                 enforce_flow: bool = True, cold_fold: ColdFoldRoot | None = None):
        if context not in CONTEXTS:
            raise ValueError(f"unknown context {context!r}; expected one of {CONTEXTS}")
        self.spec = load_spec()
        self.state = state if isinstance(state, TauState) else TauState(state)
        errs = self.state.validate(context)
        if errs:
            raise ValueError(f"initial state is not valid in context {context!r}:\n" + "\n".join(errs))
        self.context = context
        self._lock = threading.RLock()
        self.enforce_flow = enforce_flow
        self.engaged_overrides: set[str] = set()
        self.completed: set[str] = set()       # commands that have succeeded at least once
        self.history: list[dict] = []          # one record per command, override and release
        self.cold_fold = cold_fold             # the Cold Fold run this runtime stands on

    def attach_cold_fold(self, root: ColdFoldRoot, timestamp: str | None = None) -> dict:
        """Attach the Cold Fold run that the gated commands (INIT_CORE) depend on.
        Every attachment is recorded in the history with the run's digest."""
        with self._lock:
            if not isinstance(root, ColdFoldRoot):
                raise TypeError("expected a ColdFoldRoot")
            self.cold_fold = root
            return self._record("ATTACH_COLD_FOLD", {"digest": root.digest, "fold_formed": root.fold_formed},
                                timestamp or _now(), SUCCESS, {}, [])

    # commands -----------------------------------------------------------
    def handle(self, request: Mapping[str, Any]) -> dict:
        """Execute an ``ExecuteCommandRequest`` ({command, payload?, timestamp})."""
        with self._lock:
            return self._handle(request)

    def _handle(self, request: Mapping[str, Any]) -> dict:
        schema = {**load_state_schema()["$defs"]["ExecuteCommandRequest"]}
        errs = [e.message for e in Draft202012Validator(schema).iter_errors(dict(request))]
        if not errs and not _is_date_time(request["timestamp"]):
            errs = [f"timestamp {request['timestamp']!r} is not an RFC 3339 date-time"]
        if errs:
            return self._record(str(request.get("command")), request.get("payload"),
                                request.get("timestamp") or _now(), FAILED, {},
                                [{"error": "request", "detail": m} for m in errs])
        return self.execute(request["command"], request.get("payload"), request["timestamp"])

    def execute(self, command: str, payload: Mapping[str, Any] | None = None,
                timestamp: str | None = None) -> dict:
        with self._lock:
            return self._execute(command, copy.deepcopy(dict(payload or {})), timestamp or _now())

    def _execute(self, command: str, payload: dict, ts: str) -> dict:
        cmd = self.spec.commands.get(command)
        if cmd is None:
            return self._fail(command, payload, ts, "unknown_command",
                              f"{command} is not a TAU command")

        root_note = []
        handoff: dict[str, Any] = {}   # core values the Cold Fold hands over at INIT_CORE
        if command in self.spec.root_gates:   # root.gates in tau_schema.yaml
            root = self.cold_fold
            if root is None:
                return self._fail(command, payload, ts, "cold_fold",
                                  f"{command} needs a Cold Fold run in which the fold has formed; "
                                  "none attached")
            if not root.backed_by_run:
                return self._fail(command, payload, ts, "cold_fold",
                                  f"Cold Fold record {root.digest[:12]} is not backed by an engine run")
            if not root.fold_formed:
                return self._fail(command, payload, ts, "cold_fold",
                                  f"the fold has not formed in Cold Fold run {root.digest[:12]}")
            root_note = [{"cold_fold": root.digest}]   # which run opened the gate
            if command == "INIT_CORE":
                # The hand-off (root.output_to_core_mapping): tension sets curvature and
                # echo sets spin_rate (Conductor, 2026-12-06 / 2026-12-07). Each value is
                # read once and comes from the Cold Fold, not the caller: tension at the
                # fold step, echo after the dynamo first spins.
                for output, var in self.spec.root_handoff:
                    value = root.handoff_value(output)
                    if value is None:
                        return self._fail(command, payload, ts, "cold_fold",
                                          f"Cold Fold run {root.digest[:12]} has no {output} to hand "
                                          f"over ({HANDOFF_FIELDS[output]} is empty)")
                    given = payload.get(var, value)
                    if given != value:
                        return self._fail(command, payload, ts, "cold_fold",
                                          f"{var} comes from the Cold Fold {output} "
                                          f"({value}), not from the payload ({given})")
                    handoff[var] = value
                    root_note[0][f"{var}_from_{output}"] = value
                # Recorded only, no core variable: band (Conductor, 2026-12-07).
                for output in self.spec.root_recorded:
                    root_note[0][HANDOFF_FIELDS[output]] = root.handoff_value(output)
                payload = {**payload, **handoff}

        if self.enforce_flow and cmd.predecessor and cmd.predecessor not in self.completed:
            return self._fail(command, payload, ts, "flow",
                              f"{command} runs after {cmd.predecessor} (Command Dependency Graph)")

        if cmd.read_only:
            if payload:
                return self._fail(command, payload, ts, "payload", f"{command} takes no payload")
            report = {cmd.layer: {v: self.state.get(cmd.layer, v) for v in cmd.variables}}
            return self._ok(command, payload, ts, {}, [{"check": command, "values": report}])

        for name, layer in self.spec.overrides.items():
            if name in self.engaged_overrides and layer == cmd.layer:
                return self._fail(command, payload, ts, "override",
                                  f"{name} is engaged on {layer}; {command} refused")

        if command == "ROUTE_SIGNAL" and "C2" in self.state.rule_violations("routing"):
            return self._fail(command, payload, ts, "C2", f"violated {RULES['C2'][1]}")

        values = dict(payload)   # payload itself is kept whole for the history
        invariants = values.pop("invariants", None) if command == "LOAD_INVARIANTS" else None
        unknown = set(values) - set(cmd.variables) - set(handoff)
        if unknown or (not values and invariants is None):
            return self._fail(command, payload, ts, "payload",
                              f"{command} sets {list(cmd.variables)}; got {sorted(payload)}")

        new = self.state.with_updates(cmd.layer, values, invariants)
        errs = new.schema_errors()
        if errs:
            return self._fail(command, payload, ts, "schema", errs)
        broken = new.rule_violations(self.context)
        if broken:
            return self._fail(command, payload, ts, "rules",
                              [f"{r}: violated {RULES[r][1]}" for r in broken])
        return self._ok(command, payload, ts, self.state.diff(new), root_note, new_state=new)

    # overrides ----------------------------------------------------------
    def engage_override(self, name: str, timestamp: str | None = None) -> dict:
        return self._set_override(name, True, timestamp)

    def release_override(self, name: str, timestamp: str | None = None) -> dict:
        return self._set_override(name, False, timestamp)

    def _set_override(self, name: str, engage: bool, timestamp: str | None) -> dict:
        with self._lock:
            return self._set_override_locked(name, engage, timestamp or _now())

    def _set_override_locked(self, name: str, engage: bool, ts: str) -> dict:
        label = "ENGAGE_OVERRIDE" if engage else "RELEASE_OVERRIDE"
        if name not in self.spec.overrides:
            return self._record(label, {"override": name}, ts, FAILED, {},
                                [{"error": "unknown_override", "detail": name}])
        (self.engaged_overrides.add if engage else self.engaged_overrides.discard)(name)
        return self._record(label, {"override": name}, ts, SUCCESS, {}, [])

    # diagnostics --------------------------------------------------------
    def run_diagnostics(self, context: str | None = None) -> list[dict]:
        """See ``diagnose``; context defaults to ``all``."""
        with self._lock:
            return diagnose(self.state, context or "all", self.engaged_overrides)

    # persistence --------------------------------------------------------
    def snapshot(self) -> dict:
        with self._lock:
            return self._snapshot()

    def _snapshot(self) -> dict:
        return {"tau_runtime_snapshot": SNAPSHOT_VERSION, "spec_version": self.spec.version,
                "context": self.context, "enforce_flow": self.enforce_flow,
                "state": self.state.to_dict(),
                "engaged_overrides": sorted(self.engaged_overrides),
                "completed": sorted(self.completed),
                "history": copy.deepcopy(self.history),
                "cold_fold": self.cold_fold.to_dict() if self.cold_fold else None}

    @classmethod
    def restore(cls, snap: Mapping[str, Any]) -> "TauRuntime":
        version = snap.get("tau_runtime_snapshot")
        if version not in (1, 2, 3, SNAPSHOT_VERSION):
            raise ValueError(f"not a readable TAU runtime snapshot (version {version!r})")
        root = snap.get("cold_fold") if version >= 2 else None   # version 1 had no Cold Fold
        gated_done = sorted(set(snap["completed"]) & set(load_spec().root_gates))
        if gated_done and root is None:
            raise ValueError(f"snapshot records {gated_done} as done but carries no Cold Fold run; "
                             "it was saved before the Cold Fold gate and cannot be restored as is")
        rt = cls(snap["state"], context=snap["context"], enforce_flow=snap["enforce_flow"],
                 cold_fold=ColdFoldRoot.from_dict(root) if root else None)
        rt.engaged_overrides = set(snap["engaged_overrides"])
        rt.completed = set(snap["completed"])
        rt.history = copy.deepcopy(list(snap["history"]))
        return rt

    # internals ----------------------------------------------------------
    def _ok(self, command, payload, ts, delta, diags, new_state=None):
        # Build the history record first, then commit state, flow progress and
        # history together, so a failure while recording changes nothing.
        record, response = self._make_record(command, payload, ts, SUCCESS, delta, diags)
        if new_state is not None:
            self.state = new_state
        self.completed.add(command)
        self.history.append(record)
        return response

    def _fail(self, command, payload, ts, kind, detail):
        return self._record(command, payload, ts, FAILED, {}, [{"error": kind, "detail": detail}])

    def _make_record(self, command, payload, ts, status, delta, diags):
        response = {"status": status, "state_delta": copy.deepcopy(delta),
                    "diagnostics": copy.deepcopy(diags)}
        record = {"seq": len(self.history) + 1, "command": command,
                  "payload": copy.deepcopy(payload), "timestamp": ts, **copy.deepcopy(response)}
        return record, response

    def _record(self, command, payload, ts, status, delta, diags):
        record, response = self._make_record(command, payload, ts, status, delta, diags)
        self.history.append(record)
        return response

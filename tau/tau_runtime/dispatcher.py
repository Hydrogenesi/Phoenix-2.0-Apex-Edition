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
  HardSeal) refuses write commands on its layer until it is released.
"""
from __future__ import annotations

import copy
import datetime as _dt
from typing import Any, Mapping

from jsonschema import Draft202012Validator

from .spec import load_spec, load_state_schema
from .state import TauState
from .validator import CONTEXTS, RULES

SUCCESS, FAILED = "SUCCESS", "FAILED"


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


class TauRuntime:
    def __init__(self, state: TauState | Mapping[str, Any], *, context: str = "nominal",
                 enforce_flow: bool = True):
        if context not in CONTEXTS:
            raise ValueError(f"unknown context {context!r}; expected one of {CONTEXTS}")
        self.spec = load_spec()
        self.state = state if isinstance(state, TauState) else TauState(state)
        errs = self.state.schema_errors()
        if errs:
            raise ValueError("initial state does not match the state schema:\n" + "\n".join(errs))
        self.context = context
        self.enforce_flow = enforce_flow
        self.engaged_overrides: set[str] = set()
        self.completed: set[str] = set()       # commands that have succeeded at least once
        self.history: list[dict] = []          # one record per command, override and release

    # commands -----------------------------------------------------------
    def handle(self, request: Mapping[str, Any]) -> dict:
        """Execute an ``ExecuteCommandRequest`` ({command, payload?, timestamp})."""
        schema = {**load_state_schema()["$defs"]["ExecuteCommandRequest"]}
        errs = [e.message for e in Draft202012Validator(schema).iter_errors(dict(request))]
        if errs:
            return self._record(str(request.get("command")), request.get("payload"),
                                request.get("timestamp") or _now(), FAILED, {},
                                [{"error": "request", "detail": m} for m in errs])
        return self.execute(request["command"], request.get("payload"), request["timestamp"])

    def execute(self, command: str, payload: Mapping[str, Any] | None = None,
                timestamp: str | None = None) -> dict:
        ts = timestamp or _now()
        payload = dict(payload or {})
        cmd = self.spec.commands.get(command)
        if cmd is None:
            return self._fail(command, payload, ts, "unknown_command",
                              f"{command} is not a TAU command")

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

        invariants = payload.pop("invariants", None) if command == "LOAD_INVARIANTS" else None
        unknown = set(payload) - set(cmd.variables)
        if unknown or (not payload and invariants is None):
            return self._fail(command, payload, ts, "payload",
                              f"{command} sets {list(cmd.variables)}; got {sorted(payload)}")

        new = self.state.with_updates(cmd.layer, payload, invariants)
        errs = new.schema_errors()
        if errs:
            return self._fail(command, payload, ts, "schema", errs)
        broken = new.rule_violations(self.context)
        if broken:
            return self._fail(command, payload, ts, "rules",
                              [f"{r}: violated {RULES[r][1]}" for r in broken])
        delta = self.state.diff(new)
        self.state = new
        return self._ok(command, payload, ts, delta, [])

    # overrides ----------------------------------------------------------
    def engage_override(self, name: str, timestamp: str | None = None) -> dict:
        return self._set_override(name, True, timestamp)

    def release_override(self, name: str, timestamp: str | None = None) -> dict:
        return self._set_override(name, False, timestamp)

    def _set_override(self, name: str, engage: bool, timestamp: str | None) -> dict:
        ts = timestamp or _now()
        label = "ENGAGE_OVERRIDE" if engage else "RELEASE_OVERRIDE"
        if name not in self.spec.overrides:
            return self._record(label, {"override": name}, ts, FAILED, {},
                                [{"error": "unknown_override", "detail": name}])
        (self.engaged_overrides.add if engage else self.engaged_overrides.discard)(name)
        return self._record(label, {"override": name}, ts, SUCCESS, {}, [])

    # diagnostics --------------------------------------------------------
    def run_diagnostics(self, context: str | None = None) -> list[dict]:
        """One result per diagnostic (Core, Apex, Harmonic, Shell Check).

        The diagnostic table gives no inputs or thresholds, so each check
        reports the C-rules that belong to its layer, with the table's
        corrective command and escalation override.
        """
        ctx = context or "all"
        broken = set(self.state.rule_violations(ctx)) if not self.state.schema_errors() else set()
        out = []
        for d in self.spec.diagnostics:
            rules = [r for r, (layer, *_ ) in RULES.items() if layer == d.layer]
            violated = sorted(set(rules) & broken)
            out.append({"name": d.name, "layer": d.layer, "inputs": None, "thresholds": None,
                        "rules": rules, "violated": violated,
                        "status": "VIOLATION" if violated else "OK",
                        "corrective_command": d.corrective_command,
                        "escalation_override": d.escalation_override,
                        "override_engaged": d.escalation_override in self.engaged_overrides})
        return out

    # persistence --------------------------------------------------------
    def snapshot(self) -> dict:
        return {"tau_runtime_snapshot": 1, "spec_version": self.spec.version,
                "context": self.context, "enforce_flow": self.enforce_flow,
                "state": self.state.to_dict(),
                "engaged_overrides": sorted(self.engaged_overrides),
                "completed": sorted(self.completed),
                "history": copy.deepcopy(self.history)}

    @classmethod
    def restore(cls, snap: Mapping[str, Any]) -> "TauRuntime":
        if snap.get("tau_runtime_snapshot") != 1:
            raise ValueError("not a TAU runtime snapshot")
        rt = cls(snap["state"], context=snap["context"], enforce_flow=snap["enforce_flow"])
        rt.engaged_overrides = set(snap["engaged_overrides"])
        rt.completed = set(snap["completed"])
        rt.history = copy.deepcopy(list(snap["history"]))
        return rt

    # internals ----------------------------------------------------------
    def _ok(self, command, payload, ts, delta, diags):
        self.completed.add(command)
        return self._record(command, payload, ts, SUCCESS, delta, diags)

    def _fail(self, command, payload, ts, kind, detail):
        return self._record(command, payload, ts, FAILED, {}, [{"error": kind, "detail": detail}])

    def _record(self, command, payload, ts, status, delta, diags):
        response = {"status": status, "state_delta": copy.deepcopy(delta),
                    "diagnostics": copy.deepcopy(diags)}
        self.history.append({"seq": len(self.history) + 1, "command": command,
                             "payload": copy.deepcopy(payload), "timestamp": ts, **response})
        return response

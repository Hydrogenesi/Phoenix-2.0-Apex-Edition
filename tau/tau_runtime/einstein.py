"""Einstein Engine operator dispatch.

Decided (Conductor, 2026-12-07, OPEN_ISSUES #2): the Einstein Engine operators
SPARK, RISE, TAU_OP, SIGMA, MERGE, FORK, CROWN are a higher-level family above
TAU, and each one dispatches to one or more TAU commands.

Decided (Conductor, 2026-12-15, "CROWN"): CROWN invokes FLQG₁ and FLQG₂. A
mapping names an Apex Engine stage as ``apex:FLQG1`` or ``apex:FLQG2``.

Decided (Conductor, 2026-12-16, OPEN_ISSUES #2):

* failure handling: an operator stops at its first failed target, reports
  what ran before it, and undoes nothing (no rollback);
* retries: an Apex stage that is already active counts as a successful no-op
  (``already_active: True`` on its step), so an operator can be re-run after a
  partial failure and finish. TAU commands are not affected;
* persistence: the caller saves. ``invoke`` never writes Apex or TAU state;
* concurrency: one writer at a time (no locking).

Decided (Conductor, 2026-12-21, "Open the draft PR"): the full mapping in
``command_mapping`` in ``tau_schema.yaml`` (OPEN_ISSUES #2). Invoked from SPARK
to CROWN, the operators run the 15 flow commands once each, in flow order. An
operator with no entry in a mapping is still refused.

A target is either a TAU command name (run on a ``TauRuntime``) or
``apex:<STAGE>`` (run on an object with ``activate(stage)``, such as
``tools/apex_engine.py``'s ``ApexEngine``). Mappings are checked and copied
when an ``EinsteinEngine`` is built.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import yaml

from .dispatcher import FAILED, SUCCESS
from .spec import SPEC_YAML_PATH

APEX_PREFIX = "apex:"
# Apex Engine stage names, from the activation commands in
# Phoenix/apex-engine/v2.1-cycles/cycle-invocation.md.
APEX_STAGES = ("FLQG1", "FLQG2", "REPRODUCTION", "RELATIVITY", "TOR1", "TOR2", "TOR3", "TOE")


def load_operator_spec() -> dict:
    raw = yaml.safe_load(SPEC_YAML_PATH.read_text(encoding="utf-8"))
    return raw["external_dependencies"]["einstein_engine_operators"]


def schema_mapping():
    """The operator -> targets mapping from tau_schema.yaml, or None while it is ``undefined``."""
    m = load_operator_spec().get("command_mapping")
    return None if m in (None, "undefined") else m


class EinsteinEngine:
    def __init__(self, tau=None, apex=None, mapping: Mapping[str, list[str]] | None = None):
        spec = load_operator_spec()
        self.operators: tuple[str, ...] = tuple(spec["operators"])
        self.tau = tau
        self.apex = apex
        raw = mapping if mapping is not None else schema_mapping()
        self.mapping = None if raw is None else self._check_mapping(raw)

    def _check_mapping(self, mapping) -> dict[str, tuple[str, ...]]:
        """Validate a mapping and return a copy the caller cannot change."""
        if not isinstance(mapping, Mapping):
            raise TypeError(f"command_mapping must be a mapping of operator -> targets, "
                            f"got {type(mapping).__name__}")
        tau_commands = set(self.tau.spec.commands) if self.tau is not None else None
        out: dict[str, tuple[str, ...]] = {}
        for op, targets in mapping.items():
            if op not in self.operators:
                raise ValueError(f"{op!r} is not an Einstein Engine operator {self.operators}")
            if isinstance(targets, (str, bytes)) or not isinstance(targets, (list, tuple)):
                raise TypeError(f"{op}: targets must be a list, got {type(targets).__name__}")
            if not targets:
                raise ValueError(f"{op} is mapped to no targets")
            seen = set()
            for t in targets:
                if not isinstance(t, str):
                    raise TypeError(f"{op}: target {t!r} is not a string")
                if t in seen:
                    raise ValueError(f"{op}: target {t} is listed twice")
                seen.add(t)
                if t.startswith(APEX_PREFIX):
                    stage = t[len(APEX_PREFIX):]
                    if stage not in APEX_STAGES:
                        raise ValueError(f"{op} -> {t}: {stage!r} is not an Apex Engine stage {APEX_STAGES}")
                elif tau_commands is None:
                    raise ValueError(f"{op} -> {t}: a TAU target needs a TAU runtime attached")
                elif t not in tau_commands:
                    raise ValueError(f"{op} -> {t}: {t} is not a TAU command")
            out[op] = tuple(targets)
        return out

    def invoke(self, operator: str, payloads: Mapping[str, Mapping[str, Any]] | None = None) -> dict:
        """Run an operator's targets in order. ``payloads`` gives a payload per TAU command."""
        payloads = payloads or {}
        if operator not in self.operators:
            return {"operator": operator, "status": FAILED, "steps": [],
                    "error": f"{operator} is not an Einstein Engine operator"}
        if self.mapping is None:
            return {"operator": operator, "status": FAILED, "steps": [],
                    "error": "command_mapping is undefined in tau_schema.yaml (OPEN_ISSUES #2); "
                             "no operator can run until it is set"}
        targets = self.mapping.get(operator)
        if not targets:
            return {"operator": operator, "status": FAILED, "steps": [],
                    "error": f"{operator} has no targets in the mapping"}
        steps = []
        for t in targets:
            if t.startswith(APEX_PREFIX):
                stage = t[len(APEX_PREFIX):]
                if self.apex is None:
                    rec = {"stage": stage, "status": "ERROR", "detail": "no Apex Engine attached"}
                else:
                    try:
                        if hasattr(self.apex, "state"):
                            self.apex.state()      # refuse a corrupt state even for a no-op
                        is_active = getattr(self.apex, "is_active", None)
                        if is_active is not None and is_active(stage):
                            rec = {"stage": stage, "status": "ACTIVE", "already_active": True,
                                   "detail": f"{stage} was already active; counted as success"}
                        else:
                            rec = self.apex.activate(stage)
                    except ValueError as e:   # e.g. apex_engine.StateError: corrupt Apex state
                        rec = {"stage": stage, "status": "ERROR", "detail": f"Apex state is invalid: {e}"}
                ok = rec.get("status") == "ACTIVE"
                steps.append({"target": t, "status": SUCCESS if ok else FAILED, "result": rec})
            else:
                if self.tau is None:
                    res = {"status": FAILED, "diagnostics": [{"error": "no TAU runtime attached"}]}
                else:
                    res = self.tau.execute(t, payloads.get(t))
                ok = res.get("status") == SUCCESS
                steps.append({"target": t, "status": SUCCESS if ok else FAILED, "result": res})
            if not ok:
                return {"operator": operator, "status": FAILED, "steps": steps,
                        "error": f"stopped at {t}; earlier targets were not undone"}
        return {"operator": operator, "status": SUCCESS, "steps": steps}

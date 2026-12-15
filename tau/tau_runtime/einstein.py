"""Einstein Engine operator dispatch (draft).

Decided (Conductor, 2026-12-07, OPEN_ISSUES #2): the Einstein Engine operators
SPARK, RISE, TAU_OP, SIGMA, MERGE, FORK, CROWN are a higher-level family above
TAU, and each one dispatches to one or more TAU commands.

Not decided, and not decided here:

* which targets each operator dispatches to (``command_mapping`` in
  ``tau_schema.yaml`` is ``undefined``), so every operator is refused until
  that mapping exists;
* whether an operator may also dispatch to an Apex Engine stage such as
  FLQG₁ or FLQG₂. This draft lets a mapping name one as ``apex:FLQG1`` or
  ``apex:FLQG2`` so that FLQG can be invoked through the Einstein Engine once
  an operator is bound to it.

A target is either a TAU command name (run on a ``TauRuntime``) or
``apex:<STAGE>`` (run on an object with ``activate(stage)``, such as
``tools/apex_engine.py``'s ``ApexEngine``).

Failure handling across several targets is also open (OPEN_ISSUES #2). This
draft stops at the first failed target and reports what ran before it; it does
not undo earlier targets. That is a proposal, not a decision.
"""
from __future__ import annotations

from typing import Any, Mapping

import yaml

from .dispatcher import FAILED, SUCCESS
from .spec import SPEC_YAML_PATH

APEX_PREFIX = "apex:"


def load_operator_spec() -> dict:
    raw = yaml.safe_load(SPEC_YAML_PATH.read_text(encoding="utf-8"))
    return raw["external_dependencies"]["einstein_engine_operators"]


def schema_mapping() -> dict[str, list[str]] | None:
    """The operator -> targets mapping from tau_schema.yaml, or None while it is undefined."""
    m = load_operator_spec().get("command_mapping")
    return m if isinstance(m, dict) else None


class EinsteinEngine:
    def __init__(self, tau=None, apex=None, mapping: Mapping[str, list[str]] | None = None):
        spec = load_operator_spec()
        self.operators: tuple[str, ...] = tuple(spec["operators"])
        self.tau = tau
        self.apex = apex
        self.mapping = dict(mapping) if mapping is not None else schema_mapping()
        if self.mapping is not None:
            self._check_mapping(self.mapping)

    def _check_mapping(self, mapping: Mapping[str, list[str]]) -> None:
        tau_commands = None
        if self.tau is not None:
            tau_commands = set(self.tau.spec.commands)
        for op, targets in mapping.items():
            if op not in self.operators:
                raise ValueError(f"{op} is not an Einstein Engine operator {self.operators}")
            if not targets:
                raise ValueError(f"{op} is mapped to no targets")
            for t in targets:
                if t.startswith(APEX_PREFIX):
                    continue
                if tau_commands is not None and t not in tau_commands:
                    raise ValueError(f"{op} -> {t}: {t} is not a TAU command")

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
                    rec = self.apex.activate(stage)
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

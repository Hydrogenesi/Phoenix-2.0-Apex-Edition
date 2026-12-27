"""The AMC knot: conditions that bind QPE, the Einstein Engine and TAU.

An Einstein operator runs through the knot only when every condition holds:

C1 first reset   QPE's run starts at its first beat, MERGE.
C2 valid run     QPE moves only forward through its beats, never skipping one.
C3 fold formed   QPE has reached the beat that unlocks the operator. For every
                 operator but CROWN that is ABSOLUTE_ZERO, entered from DIVIDE:
                 arrested division, the Cold Fold.
C4 crown at apex CROWN waits for QPE's APEX (from the template's ``unlocks``).
C5 order         Operators run in the Einstein order, each once, none skipped.

When a condition fails the knot returns ``BLOCKED`` with the reasons and calls
nothing. Otherwise it hands the operator to the Einstein Engine unchanged, so
the Engine's own rules (stop at the first failed target, no rollback) still
apply. The knot is *bound* (C6) when QPE is at APEX, every operator has run
with SUCCESS, and TAU has completed its whole command flow.
"""
from __future__ import annotations

import itertools
from collections.abc import Mapping
from importlib.resources import files
from typing import Any

import yaml
from tau_runtime.spec import COMMAND_FLOW

BLOCKED = "BLOCKED"
SUCCESS = "SUCCESS"


class TemplateError(ValueError):
    """The binding template is malformed."""


def load_template(text: str | None = None) -> dict:
    """Read and check the binding template (the packaged binding.yaml by default)."""
    if text is None:
        text = files("amc").joinpath("binding.yaml").read_text(encoding="utf-8")
    raw = yaml.safe_load(text)
    if not isinstance(raw, Mapping):
        raise TemplateError("the template must be a mapping")
    for key in ("status", "fingers", "qpe_order", "einstein_order", "unlocks"):
        if key not in raw:
            raise TemplateError(f"the template has no {key!r}")
    if raw["status"] not in ("proposed", "accepted"):
        raise TemplateError(f"status must be 'proposed' or 'accepted', not {raw['status']!r}")
    ids = [f.get("id") if isinstance(f, Mapping) else None for f in raw["fingers"]]
    if len(ids) != 3 or None in ids or len(set(ids)) != 3:
        raise TemplateError(f"AMC binds three distinct fingers, each with an id; got {ids}")
    for key in ("qpe_order", "einstein_order"):
        seq = raw[key]
        if not isinstance(seq, list) or not seq or len(set(seq)) != len(seq):
            raise TemplateError(f"{key} must be a non-empty list with no repeats")
    unlocks = raw["unlocks"]
    if not isinstance(unlocks, Mapping):
        raise TemplateError("unlocks must map each operator to a QPE beat")
    if set(unlocks) != set(raw["einstein_order"]):
        missing = sorted(set(raw["einstein_order"]) - set(unlocks))
        extra = sorted(set(unlocks) - set(raw["einstein_order"]))
        raise TemplateError(f"unlocks must name every operator once (missing {missing}, unknown {extra})")
    for op, beat in unlocks.items():
        if beat not in raw["qpe_order"]:
            raise TemplateError(f"{op} unlocks at {beat!r}, which is not a QPE beat")
    return dict(raw)


def _name(state: Any) -> str:
    return getattr(state, "name", str(state))


class AMCKnot:
    """Bind a QPE engine, an Einstein Engine and (through it) a TAU runtime."""

    def __init__(self, qpe, einstein, template: Mapping | None = None):
        self.template = dict(template) if template is not None else load_template()
        self.qpe = qpe
        self.einstein = einstein
        self.order: tuple[str, ...] = tuple(self.template["einstein_order"])
        self.beats: tuple[str, ...] = tuple(self.template["qpe_order"])
        self.unlocks: dict[str, str] = dict(self.template["unlocks"])
        engine_ops = getattr(einstein, "operators", None)
        if engine_ops is not None and set(engine_ops) != set(self.order):
            raise TemplateError(f"einstein_order {self.order} does not match the engine's operators {tuple(engine_ops)}")
        self.ran: list[str] = []
        self.results: list[dict] = []

    # -- QPE ---------------------------------------------------------------
    def qpe_history(self) -> list[str]:
        return [_name(s) for s in self.qpe.history]

    def _qpe_reasons(self) -> list[str]:
        hist = self.qpe_history()
        reasons = []
        if not hist or hist[0] != self.beats[0]:
            reasons.append(f"C1 first reset: QPE's run must start at {self.beats[0]}, "
                           f"not {hist[0] if hist else 'nothing'}")
        for a, b in itertools.pairwise(hist):
            if a not in self.beats or b not in self.beats:
                reasons.append(f"C2 valid run: {a if a not in self.beats else b} is not a QPE beat")
                break
            ia, ib = self.beats.index(a), self.beats.index(b)
            if ib not in (ia, ia + 1):
                reasons.append(f"C2 valid run: QPE went {a} -> {b}; a run may only stay or take the next beat")
                break
        return reasons

    def reached(self, beat: str) -> bool:
        return beat in self.qpe_history()

    # -- conditions --------------------------------------------------------
    def check(self, operator: str) -> list[str]:
        """Every unmet condition for running ``operator`` now. Empty means it may run."""
        if operator not in self.order:
            return [f"{operator} is not an Einstein operator {self.order}"]
        reasons = self._qpe_reasons()
        need = self.unlocks[operator]
        if not self.reached(need):
            label = "C4 crown at apex" if need == self.beats[-1] else "C3 fold formed"
            reasons.append(f"{label}: {operator} waits for QPE to reach {need}; "
                           f"QPE is at {_name(self.qpe.state)}")
        if operator in self.ran:
            reasons.append(f"C5 order: {operator} has already run")
        else:
            expected = self.order[len(self.ran)] if len(self.ran) < len(self.order) else None
            if operator != expected:
                reasons.append(f"C5 order: the next operator is {expected}, not {operator}")
        return reasons

    def invoke(self, operator: str, payloads: Mapping[str, Mapping[str, Any]] | None = None) -> dict:
        reasons = self.check(operator)
        if reasons:
            return {"operator": operator, "status": BLOCKED, "reasons": reasons, "steps": []}
        result = self.einstein.invoke(operator, payloads)
        self.results.append(result)
        if result.get("status") == SUCCESS:
            self.ran.append(operator)
        return result

    # -- the knot ----------------------------------------------------------
    def status(self) -> dict:
        tau = getattr(self.einstein, "tau", None)
        completed = set(getattr(tau, "completed", ()) or ())
        unmet = list(self._qpe_reasons())
        if not self.reached(self.beats[-1]):
            unmet.append(f"QPE has not reached {self.beats[-1]}")
        missing_ops = [op for op in self.order if op not in self.ran]
        if missing_ops:
            unmet.append(f"Einstein operators not yet run: {', '.join(missing_ops)}")
        if tau is None:
            unmet.append("no TAU runtime attached to the Einstein Engine")
        elif not set(COMMAND_FLOW) <= completed:
            unmet.append(f"TAU commands not yet completed: {', '.join(c for c in COMMAND_FLOW if c not in completed)}")
        return {
            "bound": not unmet,
            "template_status": self.template["status"],
            "fingers": [f["id"] for f in self.template["fingers"]],
            "qpe": self.qpe_history(),
            "einstein": list(self.ran),
            "unmet": unmet,
        }

#!/usr/bin/env python3
"""Validate a TAU runtime state against v1.1.0.

Moved here from ``validate_tau_state.py``; rules and messages are unchanged.

1. JSON Schema (``schemas/tau-state-v1.1.0.schema.json``): types and ranges.
2. Cross-field / context rules C1-C5 that JSON Schema cannot express.

Usage: python -m tau_runtime STATE.json [--context nominal|routing|always|all]
  nominal  -> C1, C3, C4, C5 (core_integrity rule applies in nominal operation)
  routing  -> C2, C3, C4, C5 (field_cohesion rule applies before signal routing)
  always   -> C3, C4, C5 only (the rules marked "always"; added for the runtime)
  all      -> C1-C5 (default)
Exit code 0 = valid, 1 = violations.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from jsonschema import Draft202012Validator

from .spec import load_state_schema

CONTEXTS = ("nominal", "routing", "always", "all")
_ALWAYS = {"nominal", "routing", "always", "all"}

RULES = {
    "C1": ("core", "core_integrity >= 0.95 (nominal operation)", {"nominal", "all"},
           lambda s: s["core"]["core_integrity"] >= 0.95),
    "C2": ("apex_engine", "field_cohesion > 0.9 (before signal routing)", {"routing", "all"},
           lambda s: s["apex_engine"]["field_cohesion"] > 0.9),
    "C3": ("geometry", "identity_cohesion >= geometry_stability", _ALWAYS,
           lambda s: s["geometry"]["identity_cohesion"] >= s["geometry"]["geometry_stability"]),
    "C4": ("shell", "shell_integrity >= 0.95", _ALWAYS,
           lambda s: s["shell"]["shell_integrity"] >= 0.95),
    "C5": ("invariants",
           "invariant aliases match runtime state (Σ.cohesion = field_cohesion, "
           "Σ.stability = geometry_stability, Φ.phase = operator_phase)", _ALWAYS,
           lambda s: "invariants" not in s or (
               s["invariants"]["sigma"]["cohesion"] == s["apex_engine"]["field_cohesion"]
               and s["invariants"]["sigma"]["stability"] == s["geometry"]["geometry_stability"]
               and s["invariants"]["phi"]["phase"] == s["apex_engine"]["operator_phase"])),
}


def schema_errors(state: dict) -> list[str]:
    v = Draft202012Validator(load_state_schema())
    return [f"schema: {'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
            for e in v.iter_errors(state)]


def rule_violations(state: dict, context: str = "all") -> list[str]:
    """Rule ids (C1..C5) violated in ``context``. Assumes the state is schema-valid."""
    if context not in CONTEXTS:
        raise ValueError(f"unknown context {context!r}; expected one of {CONTEXTS}")
    return [rid for rid, (_, _, ctxs, check) in RULES.items() if context in ctxs and not check(state)]


def validate(state: dict, context: str = "all") -> list[str]:
    errors = schema_errors(state)
    if errors:  # rules need well-typed fields
        return errors
    return [f"{rid}: violated {RULES[rid][1]}" for rid in rule_violations(state, context)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tau_runtime")
    ap.add_argument("state")
    ap.add_argument("--context", choices=CONTEXTS, default="all")
    a = ap.parse_args(argv)
    errs = validate(json.loads(pathlib.Path(a.state).read_text(encoding="utf-8")), a.context)
    for e in errs:
        print(e)
    print("VALID" if not errs else f"INVALID ({len(errs)} violation(s))")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())

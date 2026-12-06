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
import datetime as _dt
import json
import pathlib
import re
import sys
import uuid
from functools import lru_cache
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from .spec import SCHEMA_DIR, load_state_schema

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


_RFC3339 = re.compile(r"(\d{4}-\d{2}-\d{2})[Tt](\d{2}:\d{2}:\d{2})(\.\d+)?([Zz]|[+-]\d{2}:\d{2})")


def is_date_time(value: Any) -> bool:
    """RFC 3339 date-time with a time zone (JSON Schema ``format: date-time``)."""
    m = _RFC3339.fullmatch(value) if isinstance(value, str) else None
    if not m:
        return False
    try:
        _dt.datetime.strptime(f"{m[1]}T{m[2]}", "%Y-%m-%dT%H:%M:%S")
        if m[4] not in "Zz":
            _dt.datetime.strptime(m[4][1:], "%H:%M")
    except ValueError:
        return False
    return True


def _is_uuid(value: Any) -> bool:
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value.lower()
    except ValueError:
        return False


@lru_cache(maxsize=1)
def _document_validator() -> Draft202012Validator:
    """Validator for ``tau.schema.json``; resolves its $refs to the state schema."""
    doc = json.loads((SCHEMA_DIR / "tau.schema.json").read_text(encoding="utf-8"))
    registry = Registry().with_resources([
        ("tau-state-v1.1.0.schema.json", Resource.from_contents(load_state_schema())),
        ("tau.schema.json", Resource.from_contents(doc)),
    ])
    return Draft202012Validator(doc, registry=registry)


def document_errors(document: dict) -> list[str]:
    """Check a TAU document against ``tau.schema.json``, including the uuid and
    date-time formats (checked here, since jsonschema skips them by default)."""
    errors = [f"schema: {'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
              for e in _document_validator().iter_errors(document)]
    if isinstance(document, dict):
        if "id" in document and not _is_uuid(document["id"]):
            errors.append(f"format: id: {document['id']!r} is not a UUID")
        stamps = [("timestamp", document.get("timestamp"))] if "timestamp" in document else []
        trail = document.get("auditTrail")
        if isinstance(trail, list):
            stamps += [(f"auditTrail/{i}/timestamp", e.get("timestamp"))
                       for i, e in enumerate(trail) if isinstance(e, dict) and "timestamp" in e]
        errors += [f"format: {where}: {v!r} is not an RFC 3339 date-time"
                   for where, v in stamps if not is_date_time(v)]
    return errors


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

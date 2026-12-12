"""Shared helpers for the governance schema and evaluator tests."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from evaluator import load_schema, schema_errors, validator  # noqa: E402,F401

FIXTURES = Path(__file__).resolve().parent / "fixtures"
SCHEMA_NAMES = (
    "governance_policy",
    "provenance_status",
    "validation_summary",
    "status_checks",
    "merge_gate_result",
    "manifest",
)
# valid fixture file -> schema it must satisfy
VALID_FIXTURES = {
    "governance_policy_valid.json": "governance_policy",
    "provenance_v1_0_valid.json": "provenance_status",
    "validation_summary_valid.json": "validation_summary",
    "status_checks_valid.json": "status_checks",
    "merge_gate_result_valid.json": "merge_gate_result",
    "manifest_valid.json": "manifest",
}


def load_fixture(kind: str, name: str):
    return json.loads((FIXTURES / kind / name).read_text(encoding="utf-8"))


def invalid_fixtures():
    """(schema, file name) for every fixture in fixtures/invalid, named '<schema>__<case>.json'."""
    for p in sorted((FIXTURES / "invalid").glob("*.json")):
        yield p.name.split("__", 1)[0], p.name

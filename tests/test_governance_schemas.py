"""Phase 1–2: the governance schemas compile, accept valid fixtures, reject invalid ones."""
import json

import pytest
from jsonschema import Draft202012Validator

from schema_helper import (
    FIXTURES, ROOT, SCHEMA_NAMES, VALID_FIXTURES, invalid_fixtures, load_fixture,
    load_schema, schema_errors,
)


@pytest.mark.parametrize("name", SCHEMA_NAMES)
def test_schema_compiles(name):
    Draft202012Validator.check_schema(load_schema(name))


@pytest.mark.parametrize("name", SCHEMA_NAMES)
def test_schema_is_closed(name):
    """additionalProperties is false on the root and on every nested object."""
    def walk(node, where):
        if isinstance(node, dict):
            if node.get("type") == "object":
                assert node.get("additionalProperties") is False, f"{name}: open object at {where}"
            for k, v in node.items():
                walk(v, f"{where}/{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{where}/{i}")
    walk(load_schema(name), "#")


@pytest.mark.parametrize("fixture,schema", sorted(VALID_FIXTURES.items()))
def test_valid_fixture_passes(fixture, schema):
    assert schema_errors(load_fixture("valid", fixture), schema) == []


@pytest.mark.parametrize("schema,fixture", list(invalid_fixtures()))
def test_invalid_fixture_fails(schema, fixture):
    assert schema in SCHEMA_NAMES, f"{fixture}: unknown schema prefix"
    assert schema_errors(load_fixture("invalid", fixture), schema), f"{fixture} was accepted"


def test_every_schema_has_negative_fixtures():
    covered = {s for s, _ in invalid_fixtures()}
    assert covered == set(SCHEMA_NAMES)


def test_policy_file_is_valid():
    policy = json.loads((ROOT / "governance" / "governance_policy.json").read_text(encoding="utf-8"))
    assert schema_errors(policy, "governance_policy") == []


def test_policy_file_thresholds():
    """The chosen starting values: 90% coverage floor, warning budget 0, the four suites required."""
    policy = json.loads((ROOT / "governance" / "governance_policy.json").read_text(encoding="utf-8"))
    assert policy["validation"]["min_coverage_percent"] == 90
    assert policy["validation"]["max_warnings"] == 0
    assert policy["required_checks"] == ["tests", "tau", "cold-fold-engine", "cold-fold-release", "dragon", "atum", "cold-fold-framework", "amc"]


# --------------------------------------------------------------- focused contract tests
VALID_PROV = "provenance_v1_0_valid.json"


def _prov(**changes):
    d = load_fixture("valid", VALID_PROV)
    d.update(changes)
    return d


@pytest.mark.parametrize("ts", [
    "2026-12-12T08:30:00Z", "2026-12-12T08:30:00.5Z", "2026-12-12T08:30:00.123456Z",
    "2024-02-29T23:59:59Z",
])
def test_timestamp_accepted(ts):
    assert schema_errors(_prov(generated_at=ts), "provenance_status") == []


@pytest.mark.parametrize("ts", [
    "2026-12-12T08:30:00", "2026-12-12T08:30:00+00:00", "2026-12-12t08:30:00z",
    "2026-12-12T25:00:00Z", "2026-12-32T08:30:00Z", "2025-02-29T08:30:00Z",
    "2026-12-12T08:30:00.1234567Z", "", "12/12/2026",
])
def test_timestamp_rejected(ts):
    assert schema_errors(_prov(generated_at=ts), "provenance_status")


@pytest.mark.parametrize("gv,ok", [("1.0.0", True), ("1.0.1", False), ("2.0.0", False),
                                   ("1.0", False), ("", False), (None, False)])
def test_governance_version(gv, ok):
    assert (schema_errors(_prov(governance_version=gv), "provenance_status") == []) is ok


@pytest.mark.parametrize("path,ok", [
    ("manifest.json", True), ("logs/pytest.txt", True), ("a.b-c_d/e.json", True),
    ("../manifest.json", False), ("logs/../../x", False), ("..", False),
    ("/manifest.json", False), ("C:/manifest.json", False), ("c:manifest.json", False),
    ("logs\\x.json", False), ("", False), ("has space.json", False),
])
def test_artifact_path(path, ok):
    assert (schema_errors(_prov(manifest_path=path), "provenance_status") == []) is ok


@pytest.mark.parametrize("schema,fixture", sorted((s, f) for f, s in VALID_FIXTURES.items()))
def test_every_required_field_is_required(schema, fixture):
    doc = load_fixture("valid", fixture)
    for field in load_schema(schema)["required"]:
        d = dict(doc)
        del d[field]
        assert schema_errors(d, schema), f"{schema}: dropping {field!r} was accepted"


def test_fixture_dirs_exist():
    assert (FIXTURES / "valid").is_dir() and (FIXTURES / "invalid").is_dir()

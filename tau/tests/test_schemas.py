"""Phase 1: the schema files, examples and OpenAPI file are consistent."""
import json

import pytest
import yaml
from conftest import EXAMPLES, TAU, load_example
from jsonschema import Draft202012Validator

from tau_runtime import load_spec
from tau_runtime.validator import validate

SCHEMAS = TAU / "schemas"


@pytest.mark.parametrize("name", ["tau.schema.json", "tau-architecture-v1.0.0.schema.json",
                                  "tau-architecture-v1.1.0.schema.json",
                                  "tau-state-v1.1.0.schema.json"])
def test_schema_files_are_valid_draft_2020_12(name):
    Draft202012Validator.check_schema(json.loads((SCHEMAS / name).read_text(encoding="utf-8")))


def _arch(version):
    return Draft202012Validator(json.loads(
        (SCHEMAS / f"tau-architecture-v{version}.schema.json").read_text(encoding="utf-8")))


def test_v1_0_0_instance_as_written_is_missing_diagnostics_and_overrides():
    errs = {e.message for e in _arch("1.0.0").iter_errors(load_example("tau-v1.0.0.json"))}
    assert any("diagnostics" in m for m in errs) and any("overrides" in m for m in errs)


def test_v1_0_0_complete_instance_validates():
    assert list(_arch("1.0.0").iter_errors(load_example("tau-v1.0.0.complete.json"))) == []


@pytest.mark.parametrize("name,expected", [
    ("state-nominal.example.json", []),
    ("state-with-invariants.example.json", []),
    ("state-violations.example.json", ["C1", "C2", "C3", "C4"]),
    ("state-alias-mismatch.example.json", ["C5"]),
])
def test_example_states(name, expected):
    errs = validate(load_example(name), "all")
    assert [e.split(":")[0] for e in errs] == expected


def test_invariant_set_must_hold_all_three():
    errs = validate(load_example("state-missing-invariant.example.json"))
    assert len(errs) == 1 and errs[0].startswith("schema: core/invariant_set")


def test_yaml_matches_v1_0_0_complete_instance():
    """tau_schema.yaml and tau-v1.0.0.complete.json list the same layers, codes, commands, state."""
    spec = load_spec()
    inst = load_example("tau-v1.0.0.complete.json")
    assert set(inst["tau"]) == set(spec.layers)
    for key, layer in inst["tau"].items():
        assert layer["id"] == spec.layers[key]["code"]
        assert layer["symbol"] == spec.layers[key]["symbol"]
        assert set(layer["state"]) == set(spec.layers[key]["state"])
        assert set(layer["commands"]) == {c.name for c in spec.commands.values() if c.layer == key}
    assert {(d["name"], d["layer"], d["corrective_command"], d["override"]) for d in inst["diagnostics"]} \
        == {(d.name, d.layer, d.corrective_command, d.escalation_override) for d in spec.diagnostics}


def test_layer_codes_and_symbols():
    layers = load_spec().layers
    assert {k: (v["symbol"], v["code"]) for k, v in layers.items()} == {
        "core": ("◎", 8800), "apex_engine": ("▲", 7100), "geometry": ("∞", 8100), "shell": ("◯", 8900)}


def test_state_schema_layers_match_spec():
    schema = json.loads((SCHEMAS / "tau-state-v1.1.0.schema.json").read_text(encoding="utf-8"))
    refs = {k: v["$ref"].split("/")[-1] for k, v in schema["properties"].items() if k != "invariants"}
    for key, layer in load_spec().layers.items():
        assert set(schema["$defs"][refs[key]]["required"]) == set(layer["state"])


def _refs(node):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "$ref":
                yield v
            else:
                yield from _refs(v)
    elif isinstance(node, list):
        for v in node:
            yield from _refs(v)


def test_openapi_parses_and_internal_refs_resolve():
    doc = yaml.safe_load((TAU / "openapi" / "tau-openapi-v1.1.0.yaml").read_text(encoding="utf-8"))
    assert doc["openapi"].startswith("3.1")
    refs = list(_refs(doc))
    assert refs
    for ref in refs:
        assert ref.startswith("#/"), ref
        node = doc
        for part in ref[2:].split("/"):
            node = node[part]


def test_examples_folder_has_no_stray_files():
    assert sorted(p.name for p in EXAMPLES.iterdir()) == sorted([
        "state-alias-mismatch.example.json", "state-missing-invariant.example.json",
        "state-nominal.example.json", "state-violations.example.json",
        "state-with-invariants.example.json", "tau-document.example.json", "tau-v1.0.0.json",
        "tau-v1.0.0.complete.json"])

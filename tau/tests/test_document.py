"""tau.schema.json (lifecycle document) and contracts/tau-interface.yaml."""
import copy

import pytest
import yaml
from conftest import TAU, load_example

from tau_runtime import document_errors


@pytest.fixture
def doc():
    return load_example("tau-document.example.json")


def test_example_document_is_valid(doc):
    assert document_errors(doc) == []


def test_omega_sigma_phi_are_the_agreed_invariant_objects(doc):
    bad = copy.deepcopy(doc)
    bad["omega"] = {"value": 1.0}          # the draft's alternative shape is not accepted
    bad["sigma"] = {"stage": "x"}
    bad["phi"] = {"action": "run", "status": "running"}
    errs = document_errors(bad)
    assert any(e.startswith("schema: omega") for e in errs)
    assert any(e.startswith("schema: sigma") for e in errs)
    assert any(e.startswith("schema: phi") for e in errs)


def test_sigma_and_phi_keep_their_ranges(doc):
    doc["sigma"]["cohesion"] = 1.5
    doc["phi"]["phase"] = 400
    errs = document_errors(doc)
    assert any("sigma/cohesion" in e for e in errs) and any("phi/phase" in e for e in errs)


@pytest.mark.parametrize("state", ["initialized", "validated", "executing", "persisted", "archived"])
def test_lifecycle_states(doc, state):
    doc["state"] = state
    assert document_errors(doc) == []


def test_unknown_lifecycle_state(doc):
    doc["state"] = "running"
    assert any(e.startswith("schema: state") for e in document_errors(doc))


@pytest.mark.parametrize("field", ["version", "id", "timestamp", "omega", "sigma", "phi", "state"])
def test_required_fields(doc, field):
    del doc[field]
    assert any(field in e for e in document_errors(doc))


def test_audit_trail_is_optional(doc):
    del doc["auditTrail"]
    assert document_errors(doc) == []


def test_formats_are_checked(doc):
    doc["id"] = "not-a-uuid"
    doc["timestamp"] = "yesterday"
    doc["auditTrail"][1]["timestamp"] = "2026-12-06"
    errs = document_errors(doc)
    assert "format: id: 'not-a-uuid' is not a UUID" in errs
    assert any(e.startswith("format: timestamp") for e in errs)
    assert any(e.startswith("format: auditTrail/1/timestamp") for e in errs)


def test_audit_entry_needs_event_and_timestamp(doc):
    doc["auditTrail"].append({"event": "persisted"})
    assert any("auditTrail/2" in e for e in document_errors(doc))


def test_interface_contract():
    c = yaml.safe_load((TAU / "contracts" / "tau-interface.yaml").read_text(encoding="utf-8"))
    assert c["version"] == "0.1.0"
    i = c["interfaces"]
    assert list(i) == ["recon", "maker", "executor"]
    assert i["recon"]["operator"] == "Dragonfly"  # Conductor, 2026-12-20
    # each stage's output feeds the next stage's input
    assert "mapped_state" in i["recon"]["output"] and i["maker"]["input"] == ["mapped_state"]
    assert "executable_state" in i["maker"]["output"] and i["executor"]["input"] == ["executable_state"]
    assert i["executor"]["output"] == ["result_state", "diagnostics"]
    assert c["contracts"] == {"invariant": {"omega": {"required": True}},
                              "traceability": {"audit_required": True},
                              "persistence": {"checkpoint_required": True}}


def test_contract_omega_requirement_matches_schema():
    import json
    schema = json.loads((TAU / "schemas" / "tau.schema.json").read_text(encoding="utf-8"))
    assert "omega" in schema["required"]

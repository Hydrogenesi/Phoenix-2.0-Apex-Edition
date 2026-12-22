"""Einstein Engine dispatch, with FLQG₁ and FLQG₂ as Apex targets.

Decided (Conductor, 2026-12-15): CROWN invokes FLQG₁ and FLQG₂. Decided
(Conductor, 2026-12-21): the full operator -> TAU command mapping (OPEN_ISSUES #2).
Mappings built inside individual tests are fixtures, not decisions.
"""
import importlib.util

import pytest
from conftest import TAU

from tau_runtime import FAILED, SUCCESS, ColdFoldRoot, TauRuntime
from tau_runtime.einstein import EinsteinEngine, load_operator_spec, schema_mapping
from tau_runtime.spec import COMMAND_FLOW, load_spec

_spec = importlib.util.spec_from_file_location("apex_engine", TAU.parent / "tools" / "apex_engine.py")
apex_engine = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(apex_engine)

ROOT = ColdFoldRoot.run()
TEST_OP = "CROWN"


DECIDED_MAPPING = {   # Conductor 2026-12-21, "Open the draft PR"
    "SPARK": ["INIT_CORE", "LOAD_INVARIANTS"],
    "RISE": ["SPIN_UP", "STABILIZE_CORE", "PULSE_APEX"],
    "SIGMA": ["FIELD_UPDATE"],
    "TAU_OP": ["ROUTE_SIGNAL", "SYNC_APEX"],
    "FORK": ["GENERATE_HARMONICS", "ECHO_GEOMETRY"],
    "MERGE": ["PHASE_LOCK", "DAMPEN_WAVES"],
    "CROWN": ["apex:FLQG1", "apex:FLQG2", "EXPOSE_STATE", "INTERFACE_UPDATE", "SEAL_BOUNDARY"],
}
RUN_ORDER = ["SPARK", "RISE", "SIGMA", "TAU_OP", "FORK", "MERGE", "CROWN"]


def _payloads(state):
    """A payload per TAU command from the state's own values; INIT_CORE gets curvature from the Cold Fold."""
    spec = load_spec()
    out = {}
    for name, cmd in spec.commands.items():
        layer = state[cmd.layer]
        out[name] = {v: layer[v] for v in cmd.variables if v in layer}
    out["INIT_CORE"] = {"core_integrity": state["core"]["core_integrity"]}
    return out


def test_schema_mapping_is_the_decided_table():
    assert schema_mapping() == DECIDED_MAPPING


def test_schema_mapping_covers_the_command_flow_once_in_order():
    flow = [t for op in RUN_ORDER for t in DECIDED_MAPPING[op] if not t.startswith("apex:")]
    assert flow == list(COMMAND_FLOW)
    assert set(RUN_ORDER) == set(load_operator_spec()["operators"])


def test_every_operator_runs_in_order_from_the_schema_mapping(nominal):
    tau = TauRuntime(nominal, cold_fold=ROOT)
    apex = apex_engine.ApexEngine()
    ee = EinsteinEngine(tau, apex)
    payloads = _payloads(nominal)
    for op in RUN_ORDER:
        r = ee.invoke(op, payloads)
        assert r["status"] == SUCCESS, r
        assert [s["target"] for s in r["steps"]] == DECIDED_MAPPING[op]
    assert tau.completed >= set(COMMAND_FLOW)
    assert [a["stage"] for a in apex.activated] == ["FLQG1", "FLQG2"]


def test_crown_runs_flqg1_then_flqg2_first(nominal):
    apex = apex_engine.ApexEngine()
    ee = EinsteinEngine(TauRuntime(nominal, cold_fold=ROOT), apex)
    r = ee.invoke("CROWN")        # its TAU commands need the earlier operators first
    assert r["status"] == FAILED
    assert [s["target"] for s in r["steps"]] == ["apex:FLQG1", "apex:FLQG2", "EXPOSE_STATE"]
    assert [a["stage"] for a in apex.activated] == ["FLQG1", "FLQG2"]


def test_operators_without_a_mapping_entry_are_refused(nominal):
    ee = EinsteinEngine(TauRuntime(nominal, cold_fold=ROOT), apex_engine.ApexEngine(),
                        mapping={"CROWN": ["apex:FLQG1"]})
    for op in set(ee.operators) - {"CROWN"}:
        r = ee.invoke(op)
        assert r["status"] == FAILED and "no targets" in r["error"]


def test_undefined_schema_mapping_refuses_every_operator(monkeypatch):
    import tau_runtime.einstein as ein
    monkeypatch.setattr(ein, "schema_mapping", lambda: None)
    ee = ein.EinsteinEngine(apex=apex_engine.ApexEngine())
    for op in ee.operators:
        r = ee.invoke(op)
        assert r["status"] == FAILED and "undefined" in r["error"]


def test_unknown_operator(nominal):
    ee = EinsteinEngine(mapping={})
    assert ee.invoke("INIT_CORE")["status"] == FAILED


def test_operator_invokes_flqg1_then_flqg2():
    apex = apex_engine.ApexEngine()
    ee = EinsteinEngine(apex=apex, mapping={TEST_OP: ["apex:FLQG1", "apex:FLQG2"]})
    r = ee.invoke(TEST_OP)
    assert r["status"] == SUCCESS
    assert [s["result"]["output"] for s in r["steps"]] == ["Q₁ (substrate quantum space)",
                                                          "Q₂ (harmonic space)"]
    assert all(s["result"]["energy"] == "E₀" for s in r["steps"])
    assert apex.is_active("FLQG1") and apex.is_active("FLQG2")


def test_flqg2_alone_is_refused_before_flqg1():
    apex = apex_engine.ApexEngine()
    ee = EinsteinEngine(apex=apex, mapping={TEST_OP: ["apex:FLQG2"]})
    r = ee.invoke(TEST_OP)
    assert r["status"] == FAILED and "activate FLQG1 first" in r["steps"][0]["result"]["detail"]
    assert apex.activated == []


def test_operator_can_mix_tau_command_and_flqg(nominal):
    tau = TauRuntime(nominal, cold_fold=ROOT)
    apex = apex_engine.ApexEngine()
    ee = EinsteinEngine(tau, apex, mapping={TEST_OP: ["INIT_CORE", "apex:FLQG1"]})
    r = ee.invoke(TEST_OP, {"INIT_CORE": {"core_integrity": 0.99}})
    assert r["status"] == SUCCESS, r
    assert tau.completed == {"INIT_CORE"} and apex.is_active("FLQG1")


def test_stops_at_first_failure_without_undoing(nominal):
    tau = TauRuntime(nominal, cold_fold=ROOT)
    apex = apex_engine.ApexEngine()
    ee = EinsteinEngine(tau, apex, mapping={TEST_OP: ["apex:FLQG1", "SPIN_UP", "apex:FLQG2"]})
    r = ee.invoke(TEST_OP, {"SPIN_UP": {"spin_rate": 4.0}})   # SPIN_UP needs INIT_CORE first
    assert r["status"] == FAILED and [s["target"] for s in r["steps"]] == ["apex:FLQG1", "SPIN_UP"]
    assert apex.is_active("FLQG1") and not apex.is_active("FLQG2")


def test_mapping_rejects_unknown_tau_command(nominal):
    with pytest.raises(ValueError):
        EinsteinEngine(TauRuntime(nominal, cold_fold=ROOT), mapping={TEST_OP: ["NOT_A_COMMAND"]})


def test_apex_cli_flqg1_then_flqg2(tmp_path, capsys):
    st = tmp_path / "state.json"
    assert apex_engine.main(["--activate", "FLQG2", "--state", str(st)]) == 1
    assert apex_engine.main(["--activate", "FLQG1", "--state", str(st)]) == 0
    assert apex_engine.main(["--activate", "FLQG2", "--state", str(st)]) == 0
    out = capsys.readouterr().out
    assert "[Stage 1/8] FLQG₁ — Substrate Quantum Geometry" in out
    assert "[Stage 2/8] FLQG₂ — Harmonic Quantum Structure" in out


def test_cli_text_matches_cycle_invocation_doc():
    doc = (TAU.parent / "Phoenix/apex-engine/v2.1-cycles/cycle-invocation.md").read_text(encoding="utf-8")
    for key in ("FLQG1", "FLQG2"):
        block = apex_engine.render({"stage": key, "status": "ACTIVE"})
        assert block in doc, block


# Malformed mappings ---------------------------------------------------------
@pytest.mark.parametrize("bad", [[("CROWN", ["apex:FLQG1"])], "CROWN", 3, True])
def test_mapping_must_be_a_mapping(bad):
    with pytest.raises(TypeError):
        EinsteinEngine(mapping=bad)


@pytest.mark.parametrize("targets", ["apex:FLQG1", 7, {"apex:FLQG1"}, None])
def test_targets_must_be_a_list(targets):
    with pytest.raises(TypeError):
        EinsteinEngine(mapping={"CROWN": targets})


@pytest.mark.parametrize("target", [5, None, b"apex:FLQG1", ["apex:FLQG1"]])
def test_each_target_must_be_a_string(target):
    with pytest.raises(TypeError):
        EinsteinEngine(mapping={"CROWN": [target]})


def test_unknown_operator_in_mapping():
    with pytest.raises(ValueError):
        EinsteinEngine(mapping={"ZAP": ["apex:FLQG1"]})


def test_empty_target_list():
    with pytest.raises(ValueError):
        EinsteinEngine(mapping={"CROWN": []})


@pytest.mark.parametrize("target", ["apex:FLQG3", "apex:flqg1", "apex:", "apex:Q1"])
def test_unknown_apex_stage(target):
    with pytest.raises(ValueError):
        EinsteinEngine(mapping={"CROWN": [target]})


def test_duplicate_targets():
    with pytest.raises(ValueError):
        EinsteinEngine(mapping={"CROWN": ["apex:FLQG1", "apex:FLQG1"]})


def test_tau_target_needs_a_runtime():
    with pytest.raises(ValueError):
        EinsteinEngine(mapping={"CROWN": ["INIT_CORE"]})


def test_known_tau_command_accepted_with_runtime(nominal):
    ee = EinsteinEngine(TauRuntime(nominal, cold_fold=ROOT), mapping={"CROWN": ["INIT_CORE"]})
    assert ee.mapping == {"CROWN": ("INIT_CORE",)}


def test_mapping_is_copied():
    src = {"CROWN": ["apex:FLQG1"]}
    ee = EinsteinEngine(mapping=src)
    src["CROWN"].append("apex:FLQG2")
    src["SPARK"] = ["apex:FLQG2"]
    assert ee.mapping == {"CROWN": ("apex:FLQG1",)}

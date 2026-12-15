"""Einstein Engine dispatch draft, with FLQG₁ and FLQG₂ as Apex targets.

The operator bindings used here are test fixtures only. Which operator invokes
FLQG (and which TAU commands each operator invokes) is not decided
(OPEN_ISSUES #2); tau_schema.yaml keeps command_mapping: undefined.
"""
import importlib.util

import pytest
from conftest import TAU

from tau_runtime import FAILED, SUCCESS, ColdFoldRoot, TauRuntime
from tau_runtime.einstein import EinsteinEngine, schema_mapping

_spec = importlib.util.spec_from_file_location("apex_engine", TAU.parent / "tools" / "apex_engine.py")
apex_engine = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(apex_engine)

ROOT = ColdFoldRoot.run()
# Fixture binding, not a decision: SPARK below stands in for whichever operator is chosen.
TEST_OP = "SPARK"


def test_schema_mapping_is_still_undefined():
    assert schema_mapping() is None


def test_every_operator_refused_while_mapping_undefined(nominal):
    ee = EinsteinEngine(TauRuntime(nominal, cold_fold=ROOT), apex_engine.ApexEngine())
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

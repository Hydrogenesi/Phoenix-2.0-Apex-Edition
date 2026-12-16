"""Evidence for the PR #157 review: failed dispatch, partial execution, retry.

Execution policy decided by the Conductor on 2026-12-16 (OPEN_ISSUES #2):
stop at the first failed target, keep what ran, undo nothing; an Apex stage
that is already active counts as a successful no-op; the caller saves.
"""
import importlib.util
import itertools

import pytest
from conftest import TAU

from tau_runtime import FAILED, SUCCESS, ColdFoldRoot, TauRuntime
from tau_runtime.einstein import EinsteinEngine

_spec = importlib.util.spec_from_file_location("apex_engine_fail", TAU.parent / "tools" / "apex_engine.py")
ae = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ae)

ROOT = ColdFoldRoot.run()
FLQG_ORDER = ["FLQG1", "FLQG2"]
PAYLOADS = {"INIT_CORE": {"core_integrity": 0.99}, "SPIN_UP": {"spin_rate": 4.0}}


def assert_apex_valid(apex, tmp_path):
    """Apex state passes validate_state and survives a save/load round trip."""
    ae.validate_state(apex.state())
    path = tmp_path / "apex.json"
    apex.save(path)
    assert ae.ApexEngine.load(path).activated == apex.activated
    stages = [r["stage"] for r in apex.activated]
    assert stages == FLQG_ORDER[:len(stages)]


# 3. Apex integrity: every target sequence, every outcome --------------------------
TARGETS = ["apex:FLQG1", "apex:FLQG2", "INIT_CORE", "SPIN_UP"]
SEQUENCES = [list(p) for n in (1, 2, 3, 4) for p in itertools.permutations(TARGETS, n)]


@pytest.mark.parametrize("targets", SEQUENCES, ids=["+".join(s) for s in SEQUENCES])
def test_no_target_sequence_leaves_invalid_apex_state(targets, nominal, tmp_path):
    tau = TauRuntime(nominal, cold_fold=ROOT)
    apex = ae.ApexEngine()
    ee = EinsteinEngine(tau, apex, mapping={"CROWN": targets})
    r = ee.invoke("CROWN", PAYLOADS)
    assert_apex_valid(apex, tmp_path)
    ran = [s["target"] for s in r["steps"] if s["status"] == SUCCESS]
    assert [t[5:] for t in ran if t.startswith("apex:")] == [a["stage"] for a in apex.activated]
    if r["status"] == FAILED:
        assert r["steps"][-1]["status"] == FAILED
        assert all(s["status"] == SUCCESS for s in r["steps"][:-1])


@pytest.mark.parametrize("break_it", [
    lambda a: a.activated.append({"stage": "junk"}),
    lambda a: a.activated[0].update(timestamp="2026-12-15T10:00:00"),
    lambda a: a.activated.append(dict(a.activated[0])),
])
def test_corrupt_apex_state_is_refused_and_not_extended(break_it):
    apex = ae.ApexEngine()
    apex.activate("FLQG1")
    break_it(apex)
    before = [dict(r) for r in apex.activated]
    ee = EinsteinEngine(apex=apex, mapping={"CROWN": ["apex:FLQG2"]})
    r = ee.invoke("CROWN")
    assert r["status"] == FAILED and "Apex state is invalid" in r["steps"][0]["result"]["detail"]
    assert apex.activated == before          # nothing was added on top of the corrupt state


def test_no_apex_attached_fails_cleanly():
    r = EinsteinEngine(mapping={"CROWN": ["apex:FLQG1"]}).invoke("CROWN")
    assert r["status"] == FAILED and r["steps"][0]["result"]["detail"] == "no Apex Engine attached"


# 4. Partial failures (decided: stop, no rollback) ---------------------------------------------
def test_partial_failure_keeps_earlier_apex_stage(nominal, tmp_path):
    tau = TauRuntime(nominal, cold_fold=ROOT)
    apex = ae.ApexEngine()
    ee = EinsteinEngine(tau, apex, mapping={"CROWN": ["apex:FLQG1", "SPIN_UP", "apex:FLQG2"]})
    r = ee.invoke("CROWN", PAYLOADS)       # SPIN_UP needs INIT_CORE first
    assert r["status"] == FAILED
    assert r["error"] == "stopped at SPIN_UP; earlier targets were not undone"
    assert [s["target"] for s in r["steps"]] == ["apex:FLQG1", "SPIN_UP"]
    assert [a["stage"] for a in apex.activated] == ["FLQG1"]
    assert tau.completed == set()
    assert_apex_valid(apex, tmp_path)


def test_partial_failure_keeps_earlier_tau_command(nominal):
    tau = TauRuntime(nominal, cold_fold=ROOT)
    apex = ae.ApexEngine()
    ee = EinsteinEngine(tau, apex, mapping={"CROWN": ["INIT_CORE", "apex:FLQG2"]})
    r = ee.invoke("CROWN", PAYLOADS)       # FLQG2 needs FLQG1
    assert r["status"] == FAILED
    assert tau.completed == {"INIT_CORE"} and apex.activated == []


# 4. Retry (decided: an already-active Apex stage is a successful no-op) ----------
def test_retry_after_success_is_a_no_op_success(tmp_path):
    apex = ae.ApexEngine()
    ee = EinsteinEngine(apex=apex, mapping={"CROWN": ["apex:FLQG1", "apex:FLQG2"]})
    assert ee.invoke("CROWN")["status"] == SUCCESS
    before = [dict(r) for r in apex.activated]
    r = ee.invoke("CROWN")
    assert r["status"] == SUCCESS
    assert all(s["result"]["already_active"] for s in r["steps"])
    assert apex.activated == before            # nothing new recorded, timestamps unchanged
    assert_apex_valid(apex, tmp_path)


def test_retry_after_partial_failure_finishes(tmp_path):
    apex = ae.ApexEngine()
    calls = {"n": 0}

    class FlakyApex:
        def is_active(self, stage):
            return apex.is_active(stage)

        def state(self):
            return apex.state()

        def activate(self, stage):
            calls["n"] += 1
            if stage == "FLQG2" and calls["n"] == 2:
                return {"stage": stage, "status": "ERROR", "detail": "transient"}
            return apex.activate(stage)

    ee = EinsteinEngine(apex=FlakyApex(), mapping={"CROWN": ["apex:FLQG1", "apex:FLQG2"]})
    first = ee.invoke("CROWN")
    assert first["status"] == FAILED and [a["stage"] for a in apex.activated] == ["FLQG1"]
    r = ee.invoke("CROWN")
    assert r["status"] == SUCCESS
    assert r["steps"][0]["result"].get("already_active") is True
    assert "already_active" not in r["steps"][1]["result"]
    assert [a["stage"] for a in apex.activated] == FLQG_ORDER
    assert_apex_valid(apex, tmp_path)


def test_no_op_still_refuses_corrupt_state():
    apex = ae.ApexEngine()
    apex.activate("FLQG1")
    apex.activated.append(dict(apex.activated[0]))      # duplicate: invalid
    r = EinsteinEngine(apex=apex, mapping={"CROWN": ["apex:FLQG1"]}).invoke("CROWN")
    assert r["status"] == FAILED and "Apex state is invalid" in r["steps"][0]["result"]["detail"]


def test_apex_engine_activate_still_refuses_active_stage():
    apex = ae.ApexEngine()
    apex.activate("FLQG1")
    assert apex.activate("FLQG1")["status"] == "ERROR"


def test_invoke_never_saves(tmp_path, monkeypatch):
    """Decided: the caller saves. Dispatch writes no state file."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(ae.ApexEngine, "save", lambda *a, **k: pytest.fail("invoke saved state"))
    apex = ae.ApexEngine()
    EinsteinEngine(apex=apex, mapping={"CROWN": ["apex:FLQG1", "apex:FLQG2"]}).invoke("CROWN")
    assert list(tmp_path.iterdir()) == []


def test_completing_after_partial_failure_needs_only_the_remaining_stage(tmp_path):
    apex = ae.ApexEngine()
    apex.activate("FLQG1")
    r = EinsteinEngine(apex=apex, mapping={"CROWN": ["apex:FLQG2"]}).invoke("CROWN")
    assert r["status"] == SUCCESS
    assert [a["stage"] for a in apex.activated] == FLQG_ORDER
    assert_apex_valid(apex, tmp_path)


def test_failed_activation_survives_save_and_reload(tmp_path):
    """A failed step is never written: after reload, only completed stages exist."""
    path = tmp_path / "apex.json"
    apex = ae.ApexEngine()
    ee = EinsteinEngine(apex=apex, mapping={"CROWN": ["apex:FLQG2"]})
    assert ee.invoke("CROWN")["status"] == FAILED
    apex.save(path)
    assert ae.ApexEngine.load(path).activated == []

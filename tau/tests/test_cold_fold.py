"""The Cold Fold as the root beneath TUA: INIT_CORE waits for the fold."""
import json

import cold_fold_engine as cf
import pytest
from conftest import TAU

from tau_runtime import FAILED, SUCCESS, ColdFoldRoot, TauRuntime, load, save

GOLDEN = json.loads((TAU.parent / "cold-fold-engine" / "ci" / "golden.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def root():
    return ColdFoldRoot.run()


@pytest.fixture(scope="module")
def unfolded():
    """A run whose pipeline stops before plate 2 (StalledFold), so no fold forms."""
    return ColdFoldRoot.run(pipeline=(cf.OriginNucleus(), cf.DivisionAttempt()))


def test_default_run_forms_the_fold_and_matches_the_published_digest(root):
    assert root.fold_formed and root.fold_step == 2
    assert root.digest == GOLDEN["organism"]["digest"]
    assert (root.final_status, root.final_band, root.sealed) == ("COMPLETE", "HA-8", True)
    assert root.engine_version == cf.__version__


def test_cold_fold_run_is_deterministic(root):
    assert ColdFoldRoot.run() == root


def test_run_without_stalled_fold_has_no_fold(unfolded):
    assert not unfolded.fold_formed and unfolded.fold_step is None


def test_init_core_refused_without_a_cold_fold_run(nominal):
    rt = TauRuntime(nominal)
    r = rt.execute("INIT_CORE", {"core_integrity": 0.99})
    assert r["status"] == FAILED and r["diagnostics"][0]["error"] == "cold_fold"
    assert rt.state.get("core", "core_integrity") == 0.97
    # the flow did not advance either
    assert rt.execute("LOAD_INVARIANTS", {"invariant_set": ["OMEGA", "SIGMA", "PHI"]})["status"] == FAILED


def test_init_core_refused_until_the_fold_has_formed(nominal, unfolded):
    rt = TauRuntime(nominal, cold_fold=unfolded)
    r = rt.execute("INIT_CORE", {"core_integrity": 0.99})
    assert r["status"] == FAILED and "fold has not formed" in r["diagnostics"][0]["detail"]


def test_gate_holds_with_flow_checks_off(nominal):
    rt = TauRuntime(nominal, enforce_flow=False)
    assert rt.execute("INIT_CORE", {"core_integrity": 0.99})["status"] == FAILED


def test_attaching_a_folded_run_opens_init_core(nominal, root):
    rt = TauRuntime(nominal)
    assert rt.execute("INIT_CORE", {"core_integrity": 0.99})["status"] == FAILED
    rt.attach_cold_fold(root)
    assert rt.execute("INIT_CORE", {"core_integrity": 0.99})["status"] == SUCCESS


def test_only_init_core_is_gated(nominal):
    rt = TauRuntime(nominal, enforce_flow=False)
    assert rt.execute("CHECK_NUCLEUS")["status"] == SUCCESS
    assert rt.execute("PULSE_APEX", {"pulse_strength": 0.5})["status"] == SUCCESS


def test_engine_values_are_not_copied_into_tau_state(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root)
    before = rt.state
    rt.attach_cold_fold(root)
    assert rt.state == before


def test_snapshot_keeps_the_cold_fold_run(nominal, root, tmp_path):
    rt = TauRuntime(nominal, cold_fold=root)
    rt.execute("INIT_CORE", {"core_integrity": 0.99})
    back = load(save(rt, tmp_path / "tau.json"))
    assert back.cold_fold == root
    saved = json.loads((tmp_path / "tau.json").read_text(encoding="utf-8"))
    assert saved["cold_fold"]["digest"] == root.digest


def test_snapshot_from_before_the_root_has_none(nominal):
    snap = TauRuntime(nominal).snapshot()
    del snap["cold_fold"]
    assert TauRuntime.restore(snap).cold_fold is None

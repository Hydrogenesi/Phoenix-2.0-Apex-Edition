"""The Cold Fold as the root beneath TUA: INIT_CORE waits for the fold."""
import json

import cold_fold_engine as cf
import dataclasses

import pytest
from conftest import TAU

from tau_runtime import FAILED, SUCCESS, ColdFoldRoot, TauRuntime, load, save

GOLDEN = json.loads((TAU.parent / "cold-fold-engine" / "ci" / "golden.json").read_text(encoding="utf-8"))


def _as_if_run(root):
    """Test-only: mark a hand-altered root as engine-backed, to reach the hand-off logic."""
    object.__setattr__(root, "backed_by_run", True)
    return root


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


# --- tension sets curvature (Conductor, 2026-12-06) --------------------------

def test_spec_declares_the_gate_and_the_mapping():
    from tau_runtime import load_spec
    spec = load_spec()
    assert spec.root_gates == ("INIT_CORE",)
    assert spec.root_handoff == (("tension", "curvature"), ("echo", "spin_rate"))
    assert spec.root_recorded == ("band",)


def test_tension_at_the_fold_step_is_recorded(root):
    assert root.tension_at_fold == 1


def test_init_core_takes_curvature_from_tension(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root)
    r = rt.execute("INIT_CORE", {"core_integrity": 0.99})
    assert r["status"] == SUCCESS
    assert rt.state.get("core", "curvature") == root.tension_at_fold
    assert r["diagnostics"] == [{"cold_fold": root.digest, "curvature_from_tension": 1,
                                 "spin_rate_from_echo": 4, "band_at_fold": "HA-2"}]


def test_payload_cannot_override_curvature(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root)
    r = rt.execute("INIT_CORE", {"curvature": 5.0, "core_integrity": 0.99})
    assert r["status"] == FAILED and "comes from the Cold Fold tension" in r["diagnostics"][0]["detail"]
    assert rt.state.get("core", "curvature") == 1.2
    assert rt.execute("INIT_CORE", {"curvature": 1, "core_integrity": 0.99})["status"] == SUCCESS


def test_later_core_commands_still_set_curvature(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root, enforce_flow=False)
    rt.execute("INIT_CORE", {"core_integrity": 0.99})
    assert rt.execute("STABILIZE_CORE", {"curvature": 1.4})["status"] == SUCCESS


# --- echo sets spin_rate, after the dynamo spins (Conductor, 2026-12-07) -------

def test_echo_is_taken_after_the_dynamo_first_spins(root):
    import cold_fold_engine as cf
    trace = cf.CosmogenicEngine().run()
    step = trace.records[root.dynamo_step]
    assert step.source == "plate:4:VacuumDynamo" and step.status is cf.Status.COMPLETE
    assert root.dynamo_step > root.fold_step
    # no earlier COMPLETE dynamo step after the fold
    assert not any(r.source == "plate:4:VacuumDynamo" and r.status is cf.Status.COMPLETE
                   for r in trace.records[root.fold_step:root.dynamo_step])
    assert root.dynamo_step == 13 and root.echo_after_dynamo == step.state.echo == 4


def test_init_core_fails_if_the_dynamo_never_spun(nominal, root):
    unspun = _as_if_run(dataclasses.replace(root, dynamo_step=None, echo_after_dynamo=None))
    rt = TauRuntime(nominal, cold_fold=unspun)
    r = rt.execute("INIT_CORE", {"core_integrity": 0.99})
    assert r["status"] == FAILED and "no echo to hand over" in r["diagnostics"][0]["detail"]
    assert rt.state.get("core", "spin_rate") == 3.0


def test_init_core_takes_spin_rate_from_echo(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root)
    assert rt.execute("INIT_CORE", {"core_integrity": 0.99})["status"] == SUCCESS
    assert rt.state.get("core", "spin_rate") == root.echo_after_dynamo == 4


def test_payload_cannot_override_spin_rate_at_the_handoff(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root)
    r = rt.execute("INIT_CORE", {"spin_rate": 9.0, "core_integrity": 0.99})
    assert r["status"] == FAILED and "comes from the Cold Fold echo" in r["diagnostics"][0]["detail"]
    assert rt.state.get("core", "spin_rate") == 3.0
    assert rt.execute("INIT_CORE", {"spin_rate": 4, "core_integrity": 0.99})["status"] == SUCCESS


def test_spin_up_still_changes_spin_rate_after_the_handoff(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root, enforce_flow=False)
    rt.execute("INIT_CORE", {"core_integrity": 0.99})
    assert rt.state.get("core", "spin_rate") == 4   # from echo
    assert rt.execute("SPIN_UP", {"spin_rate": 5.0})["status"] == SUCCESS
    assert rt.state.get("core", "spin_rate") == 5.0


def test_root_saved_before_echo_handoff_still_restores(root):
    old = root.to_dict()
    del old["echo_at_fold"], old["band_at_fold"], old["dynamo_step"], old["echo_after_dynamo"]
    assert ColdFoldRoot.from_dict(old) == root
    old["tension_at_fold"] = 7
    with pytest.raises(ValueError):
        ColdFoldRoot.from_dict(old)


def test_root_with_unknown_fields_is_refused(root):
    with pytest.raises(ValueError, match="unknown fields"):
        ColdFoldRoot.from_dict({**root.to_dict(), "spin_at_fold": 1})


def test_spin_rate_follows_echo_not_tension(nominal, root):
    # In the default run tension and echo are both 1 at the fold; use a root where
    # they differ so the test shows which one spin_rate comes from.
    differing = _as_if_run(dataclasses.replace(root, tension_at_fold=2, echo_after_dynamo=3))
    rt = TauRuntime(nominal, cold_fold=differing)
    r = rt.execute("INIT_CORE", {"core_integrity": 0.99})
    assert r["status"] == SUCCESS
    assert rt.state.get("core", "curvature") == 2 and rt.state.get("core", "spin_rate") == 3
    assert r["diagnostics"][0]["curvature_from_tension"] == 2
    assert r["diagnostics"][0]["spin_rate_from_echo"] == 3


def test_spec_refuses_unknown_root_output(monkeypatch, tmp_path):
    import yaml
    from tau_runtime import spec as spec_mod
    raw = yaml.safe_load(spec_mod.SPEC_YAML_PATH.read_text(encoding="utf-8"))
    raw["root"]["output_to_core_mapping"]["ecko"] = "core_integrity"
    bad = tmp_path / "tau_schema.yaml"
    bad.write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
    monkeypatch.setattr(spec_mod, "SPEC_YAML_PATH", bad)
    spec_mod.load_spec.cache_clear()
    try:
        with pytest.raises(AssertionError, match="unknown output 'ecko'"):
            spec_mod.load_spec()
    finally:
        monkeypatch.undo()
        spec_mod.load_spec.cache_clear()


# --- band is recorded, not mapped (Conductor, 2026-12-07) --------------------

def test_band_at_the_fold_step_is_recorded(root):
    assert root.band_at_fold == "HA-2"


def test_band_touches_no_core_variable(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root)
    before = rt.state.layer("core")
    r = rt.execute("INIT_CORE", {"core_integrity": before["core_integrity"]})
    assert r["status"] == SUCCESS and r["diagnostics"][0]["band_at_fold"] == "HA-2"
    assert set(r["state_delta"]["core"]) == {"curvature", "spin_rate"}
    assert rt.state.get("core", "invariant_set") == before["invariant_set"]


# --- the gate needs a real run ------------------------------------------------

def test_hand_built_root_is_refused(nominal, root):
    forged = ColdFoldRoot(**root.to_dict())
    assert forged == root and not forged.backed_by_run
    r = TauRuntime(nominal, cold_fold=forged).execute("INIT_CORE", {"core_integrity": 0.99})
    assert r["status"] == FAILED and "not backed by an engine run" in r["diagnostics"][0]["detail"]


def test_replaced_copy_of_a_genuine_root_is_refused(nominal, root):
    forged = dataclasses.replace(root, echo_after_dynamo=9)
    assert not forged.backed_by_run
    r = TauRuntime(nominal, cold_fold=forged).execute("INIT_CORE", {"core_integrity": 0.99})
    assert r["status"] == FAILED and "not backed by an engine run" in r["diagnostics"][0]["detail"]


def test_saved_root_must_match_a_fresh_run(root):
    assert ColdFoldRoot.from_dict(root.to_dict()).backed_by_run
    tampered = {**root.to_dict(), "digest": "0" * 64}
    with pytest.raises(ValueError, match="does not match"):
        ColdFoldRoot.from_dict(tampered)


class _NotTheFoldPlate(cf.Plate):
    """Labelled StalledFold but not plate 2: must not count as the fold forming."""
    number = 99
    label = "StalledFold"

    def check(self, state):
        return ()

    def apply(self, state):
        return state.evolve(folded=True)

    def verify(self, before, after):
        return ()


def test_only_plate_2_counts_as_the_fold():
    trace = cf.CosmogenicEngine(pipeline=(cf.OriginNucleus(), _NotTheFoldPlate())).run(max_passes=1)
    assert any(rec.source == "plate:99:StalledFold" and rec.state.folded for rec in trace)
    r = ColdFoldRoot.from_trace(trace)
    assert not r.fold_formed


def test_attachments_are_recorded(nominal, root, unfolded):
    rt = TauRuntime(nominal)
    rt.attach_cold_fold(unfolded)
    rt.attach_cold_fold(root)
    rows = [(h["command"], h["payload"]["fold_formed"]) for h in rt.history]
    assert rows == [("ATTACH_COLD_FOLD", False), ("ATTACH_COLD_FOLD", True)]
    with pytest.raises(TypeError):
        rt.attach_cold_fold(root.to_dict())


# --- snapshot versions ---------------------------------------------------------

def test_snapshot_is_version_4(nominal, root):
    assert TauRuntime(nominal, cold_fold=root).snapshot()["tau_runtime_snapshot"] == 4


def test_version_3_snapshot_with_fold_step_echo_still_loads(nominal, root):
    snap = TauRuntime(nominal, cold_fold=root).snapshot()
    snap["tau_runtime_snapshot"] = 3
    cf_rec = snap["cold_fold"]
    del cf_rec["dynamo_step"], cf_rec["echo_after_dynamo"]   # format 3 had echo_at_fold only
    assert TauRuntime.restore(snap).cold_fold == root


def test_version_2_snapshot_without_echo_and_band_still_loads(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root)
    rt.execute("INIT_CORE", {"core_integrity": 0.99})
    snap = rt.snapshot()
    snap["tau_runtime_snapshot"] = 2
    for added in ("echo_at_fold", "band_at_fold", "dynamo_step", "echo_after_dynamo"):
        del snap["cold_fold"][added]
    assert TauRuntime.restore(snap).cold_fold == root


def test_old_constructor_shape_still_works(root):
    d = root.to_dict()
    added = ("echo_at_fold", "band_at_fold", "dynamo_step", "echo_after_dynamo")
    old = {k: v for k, v in d.items() if k not in added}
    assert ColdFoldRoot(*old.values()).echo_after_dynamo is None


def test_version_1_snapshot_with_init_core_done_is_refused(nominal, root):
    rt = TauRuntime(nominal, cold_fold=root)
    rt.execute("INIT_CORE", {"core_integrity": 0.99})
    snap = rt.snapshot()
    snap["tau_runtime_snapshot"] = 1
    del snap["cold_fold"]
    with pytest.raises(ValueError, match="no Cold Fold run"):
        TauRuntime.restore(snap)


def test_version_1_snapshot_before_init_core_still_loads(nominal):
    snap = TauRuntime(nominal).snapshot()
    snap["tau_runtime_snapshot"] = 1
    assert TauRuntime.restore(snap).cold_fold is None


def test_unknown_snapshot_version_is_refused(nominal):
    snap = TauRuntime(nominal).snapshot()
    snap["tau_runtime_snapshot"] = 5
    with pytest.raises(ValueError, match="version 5"):
        TauRuntime.restore(snap)

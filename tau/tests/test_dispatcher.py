"""Phase 2: state model, command dispatcher, overrides, diagnostics, persistence."""
import json
import threading

import pytest
import yaml
from conftest import TAU
from jsonschema import Draft202012Validator

from tau_runtime import (COMMAND_FLOW, FAILED, OFF_FLOW, SUCCESS, ColdFoldRoot, TauRuntime, TauState,
                         diagnose, load, save)
from tau_runtime.spec import load_state_schema

# One payload per write command in the flow; every value keeps the nominal state valid.
FLOW_PAYLOADS = {
    "INIT_CORE": {"curvature": 1.0, "core_integrity": 0.99},
    "LOAD_INVARIANTS": {"invariant_set": ["OMEGA", "SIGMA", "PHI"]},
    "SPIN_UP": {"spin_rate": 4.0},
    "STABILIZE_CORE": {"curvature": 1.1, "core_integrity": 0.98},
    "PULSE_APEX": {"pulse_strength": 0.7},
    "FIELD_UPDATE": {"field_cohesion": 0.95},
    "ROUTE_SIGNAL": {"operator_phase": 120},
    "SYNC_APEX": {"operator_phase": 180},
    "GENERATE_HARMONICS": {"harmonic_profile": [1, 2, 3, 5]},
    "ECHO_GEOMETRY": {"geometry_stability": 0.92},
    "PHASE_LOCK": {"phase_alignment": 0.95},
    "DAMPEN_WAVES": {"resonance_load": 0.1},
    "EXPOSE_STATE": {"exposure_level": 0.2},
    "INTERFACE_UPDATE": {"interface_status": "ACTIVE"},
    "SEAL_BOUNDARY": {"shell_integrity": 0.99, "boundary_pressure": 1.1},
}
# The Cold Fold is the root beneath TUA; INIT_CORE needs a run in which the fold formed.
ROOT = ColdFoldRoot.run()


def rt_with_root(state, **kw):
    return TauRuntime(state, cold_fold=ROOT, **kw)


OPENAPI = yaml.safe_load((TAU / "openapi" / "tau-openapi-v1.1.0.yaml").read_text(encoding="utf-8"))
RESPONSE = Draft202012Validator(load_state_schema()["$defs"]["ExecuteCommandResponse"])


def run_flow(rt, upto=None):
    for name in COMMAND_FLOW:
        r = rt.execute(name, FLOW_PAYLOADS[name])
        assert r["status"] == SUCCESS, (name, r)
        if name == upto:
            return


def test_flow_and_payloads_cover_all_twenty_commands(nominal):
    rt = rt_with_root(nominal)
    assert set(FLOW_PAYLOADS) == set(COMMAND_FLOW)
    assert len(rt.spec.commands) == 20 and set(COMMAND_FLOW) | set(OFF_FLOW) == set(rt.spec.commands)


def test_full_command_flow_succeeds_and_responses_match_schema(nominal):
    rt = rt_with_root(nominal)
    run_flow(rt)
    for rec in rt.history:
        resp = {k: rec[k] for k in ("status", "state_delta", "diagnostics")}
        assert list(RESPONSE.iter_errors(resp)) == []
    assert rt.state.get("shell", "shell_integrity") == 0.99
    assert rt.state.validate("all") == []


def test_state_delta_lists_only_changed_values(nominal):
    rt = rt_with_root(nominal)
    r = rt.execute("INIT_CORE", {"core_integrity": 0.97})
    # core_integrity was already 0.97; curvature comes from the Cold Fold tension (1)
    # and spin_rate from its echo after the dynamo first spins (4)
    assert r["state_delta"] == {"core": {"curvature": 1, "spin_rate": 4}}


def test_flow_order_is_enforced(nominal):
    rt = rt_with_root(nominal)
    r = rt.execute("SPIN_UP", {"spin_rate": 5.0})
    assert r["status"] == FAILED and r["diagnostics"][0]["error"] == "flow"
    assert "LOAD_INVARIANTS" in r["diagnostics"][0]["detail"]
    assert rt.state.get("core", "spin_rate") == 3.0


def test_flow_can_be_turned_off(nominal):
    rt = rt_with_root(nominal, enforce_flow=False)
    assert rt.execute("SEAL_BOUNDARY", {"shell_integrity": 0.97})["status"] == SUCCESS


@pytest.mark.parametrize("name", OFF_FLOW)
def test_off_flow_commands_need_no_predecessor(nominal, name):
    rt = rt_with_root(nominal)
    cmd = rt.spec.commands[name]
    payload = {} if cmd.read_only else {
        "VALIDATE_OPERATOR": {"apex_validity": True},
        "BREATH_SHELL": {"boundary_pressure": 0.9}}[name]
    assert rt.execute(name, payload)["status"] == SUCCESS


def test_check_commands_read_and_change_nothing(nominal):
    rt = rt_with_root(nominal)
    before = rt.state
    r = rt.execute("CHECK_NUCLEUS")
    assert r["status"] == SUCCESS and r["state_delta"] == {}
    assert r["diagnostics"][0]["values"]["core"] == {
        "curvature": 1.2, "spin_rate": 3.0, "core_integrity": 0.97,
        "invariant_set": ["OMEGA", "SIGMA", "PHI"]}
    assert rt.state == before
    assert rt.execute("CHECK_BOUNDARY", {"shell_integrity": 1})["status"] == FAILED


def test_command_may_only_set_its_own_variables(nominal):
    rt = rt_with_root(nominal)
    r = rt.execute("INIT_CORE", {"invariant_set": ["OMEGA", "SIGMA", "PHI"]})
    assert r["status"] == FAILED and r["diagnostics"][0]["error"] == "payload"
    assert rt_with_root(nominal, enforce_flow=False).execute("SPIN_UP", {})["status"] == FAILED


def test_unknown_command(nominal):
    r = rt_with_root(nominal).execute("SPARK")
    assert r["status"] == FAILED and r["diagnostics"][0]["error"] == "unknown_command"


def test_schema_violation_is_rejected_and_state_kept(nominal):
    rt = rt_with_root(nominal)
    r = rt.execute("INIT_CORE", {"core_integrity": 1.5})
    assert r["status"] == FAILED and r["diagnostics"][0]["error"] == "schema"
    assert rt.state.get("core", "core_integrity") == 0.97


def test_rule_c1_applies_in_nominal_context(nominal):
    rt = rt_with_root(nominal)
    r = rt.execute("INIT_CORE", {"core_integrity": 0.9})
    assert r["status"] == FAILED and r["diagnostics"][0]["detail"][0].startswith("C1")
    rt2 = rt_with_root(nominal, context="always")
    assert rt2.execute("INIT_CORE", {"core_integrity": 0.9})["status"] == SUCCESS


def test_rules_c3_c4_always_apply(nominal):
    rt = rt_with_root(nominal, context="always", enforce_flow=False)
    r3 = rt.execute("ECHO_GEOMETRY", {"geometry_stability": 0.99})
    r4 = rt.execute("SEAL_BOUNDARY", {"shell_integrity": 0.5})
    assert r3["diagnostics"][0]["detail"][0].startswith("C3")
    assert r4["diagnostics"][0]["detail"][0].startswith("C4")


def test_route_signal_checks_c2_first(nominal):
    rt = rt_with_root(nominal)
    run_flow(rt, upto="PULSE_APEX")
    assert rt.execute("FIELD_UPDATE", {"field_cohesion": 0.85})["status"] == SUCCESS
    r = rt.execute("ROUTE_SIGNAL", {"operator_phase": 10})
    assert r["status"] == FAILED and r["diagnostics"][0]["error"] == "C2"
    rt.execute("FIELD_UPDATE", {"field_cohesion": 0.95})
    assert rt.execute("ROUTE_SIGNAL", {"operator_phase": 10})["status"] == SUCCESS


def test_invariant_aliases_follow_runtime_variables(with_invariants):
    rt = rt_with_root(with_invariants, enforce_flow=False)
    rt.execute("FIELD_UPDATE", {"field_cohesion": 0.96})
    rt.execute("ECHO_GEOMETRY", {"geometry_stability": 0.91})
    rt.execute("SYNC_APEX", {"operator_phase": 270})
    inv = rt.state.invariants
    assert inv["sigma"] == {"cohesion": 0.96, "stability": 0.91}
    assert inv["phi"]["phase"] == 270 and inv["phi"]["reference_frame"] == "TUA"
    assert rt.state.validate("all") == []


def test_load_invariants_sets_omega_sigma_phi(nominal):
    rt = rt_with_root(nominal)
    rt.execute("INIT_CORE", {"core_integrity": 0.99})
    inv = {"omega": {"identity_id": "TUA-0", "continuity_hash": "abc"},
           "sigma": {"cohesion": 0.93, "stability": 0.9},
           "phi": {"reference_frame": "TUA", "phase": 90}}
    r = rt.execute("LOAD_INVARIANTS", {"invariant_set": ["OMEGA", "SIGMA", "PHI"], "invariants": inv})
    assert r["status"] == SUCCESS and rt.state.invariants == inv
    assert rt.history[-1]["payload"]["invariants"] == inv   # history keeps the whole payload


def test_load_invariants_rejects_mismatched_alias(nominal):
    rt = rt_with_root(nominal)
    rt.execute("INIT_CORE", {"core_integrity": 0.99})
    inv = {"omega": {"identity_id": "TUA-0", "continuity_hash": "abc"},
           "sigma": {"cohesion": 0.5, "stability": 0.9},
           "phi": {"reference_frame": "TUA", "phase": 90}}
    r = rt.execute("LOAD_INVARIANTS", {"invariant_set": ["OMEGA", "SIGMA", "PHI"], "invariants": inv})
    assert r["status"] == FAILED and r["diagnostics"][0]["detail"][0].startswith("C5")
    assert rt.state.invariants is None


def test_load_invariants_requires_all_three(nominal):
    rt = rt_with_root(nominal)
    rt.execute("INIT_CORE", {"core_integrity": 0.99})
    r = rt.execute("LOAD_INVARIANTS", {"invariant_set": ["OMEGA", "SIGMA"]})
    assert r["status"] == FAILED and r["diagnostics"][0]["error"] == "schema"


def test_override_blocks_writes_on_its_layer_only(nominal):
    rt = rt_with_root(nominal, enforce_flow=False)
    assert rt.engage_override("Core Lockdown")["status"] == SUCCESS
    r = rt.execute("SPIN_UP", {"spin_rate": 5.0})
    assert r["status"] == FAILED and r["diagnostics"][0]["error"] == "override"
    assert rt.execute("CHECK_NUCLEUS")["status"] == SUCCESS
    assert rt.execute("PULSE_APEX", {"pulse_strength": 0.5})["status"] == SUCCESS
    rt.release_override("Core Lockdown")
    assert rt.execute("SPIN_UP", {"spin_rate": 5.0})["status"] == SUCCESS
    assert rt.engage_override("Total Lockdown")["status"] == FAILED


def test_diagnostics_report_layer_rules_with_corrective_command(nominal):
    state = TauState(nominal).with_updates("shell", {"shell_integrity": 0.5})
    diags = {d["name"]: d for d in diagnose(state, "routing", {"Shell HardSeal"})}
    assert list(diags) == ["Core Check", "Apex Check", "Harmonic Check", "Shell Check"]
    shell = diags["Shell Check"]
    assert shell["status"] == "VIOLATION" and shell["violated"] == ["C4"]
    assert shell["corrective_command"] == "SEAL_BOUNDARY" and shell["override"] == "Shell HardSeal"
    assert shell["override_engaged"] is True
    assert all(diags[n]["status"] == "OK" for n in ("Core Check", "Apex Check", "Harmonic Check"))
    assert diags["Core Check"]["inputs"] is None and diags["Core Check"]["thresholds"] is None


def test_runtime_diagnostics_match_openapi_diagnostic_schema(nominal):
    rt = rt_with_root(nominal)
    rt.engage_override("Apex Freeze")
    diags = rt.run_diagnostics()
    validator = Draft202012Validator(OPENAPI["components"]["schemas"]["Diagnostic"])
    for d in diags:
        assert list(validator.iter_errors(d)) == []
    assert [d["override_engaged"] for d in diags] == [False, True, False, False]


def test_initial_state_must_pass_context_rules(nominal):
    nominal["shell"]["shell_integrity"] = 0.5
    with pytest.raises(ValueError, match="C4"):
        rt_with_root(nominal)


def test_handle_execute_command_request(nominal):
    rt = rt_with_root(nominal)
    r = rt.handle({"command": "INIT_CORE", "payload": {"core_integrity": 0.99},
                   "timestamp": "2026-12-05T23:00:00Z"})
    assert r["status"] == SUCCESS
    assert rt.history[-1]["timestamp"] == "2026-12-05T23:00:00Z"
    bad = rt.handle({"command": "INIT_CORE"})
    assert bad["status"] == FAILED and bad["diagnostics"][0]["error"] == "request"


@pytest.mark.parametrize("ts", ["yesterday", "2026-12-05", "2026-12-05T23:00:00", "2026-13-05T23:00:00Z", 5])
def test_handle_rejects_bad_timestamps(nominal, ts):
    rt = rt_with_root(nominal)
    r = rt.handle({"command": "INIT_CORE", "payload": {"core_integrity": 0.99}, "timestamp": ts})
    assert r["status"] == FAILED and r["diagnostics"][0]["error"] == "request"
    assert rt.state.get("core", "core_integrity") == 0.97


@pytest.mark.parametrize("ts", ["2026-12-05T23:00:00Z", "2026-12-05T23:00:00.5+01:00"])
def test_handle_accepts_rfc3339_timestamps(nominal, ts):
    rt = rt_with_root(nominal)
    assert rt.handle({"command": "INIT_CORE", "payload": {"core_integrity": 0.99},
                      "timestamp": ts})["status"] == SUCCESS


def test_initial_state_must_match_schema(nominal):
    nominal["core"]["core_integrity"] = 2
    with pytest.raises(ValueError):
        rt_with_root(nominal)


def test_history_records_every_attempt(nominal):
    rt = rt_with_root(nominal)
    rt.execute("SPIN_UP", {"spin_rate": 1.0})
    rt.execute("INIT_CORE", {"core_integrity": 0.99})
    assert [(h["seq"], h["command"], h["status"]) for h in rt.history] == [
        (1, "SPIN_UP", FAILED), (2, "INIT_CORE", SUCCESS)]


def test_state_is_not_shared_with_caller(nominal):
    rt = rt_with_root(nominal)
    nominal["core"]["curvature"] = 99
    assert rt.state.get("core", "curvature") == 1.2
    rt.state.layer("core")["curvature"] = 99
    assert rt.state.get("core", "curvature") == 1.2


def test_save_and_load_round_trip(nominal, tmp_path):
    rt = rt_with_root(nominal)
    run_flow(rt, upto="SYNC_APEX")
    rt.engage_override("Harmonic Dampening")
    path = save(rt, tmp_path / "runs" / "tau.json")
    assert not [p for p in path.parent.iterdir() if p.suffix == ".tmp"]
    back = load(path)
    assert back.snapshot() == rt.snapshot()
    # restored runtime continues the flow where it left off, override still engaged
    blocked = back.execute("GENERATE_HARMONICS", {"harmonic_profile": [1]})
    assert blocked["diagnostics"][0]["error"] == "override"
    back.release_override("Harmonic Dampening")
    assert back.execute("GENERATE_HARMONICS", {"harmonic_profile": [1]})["status"] == SUCCESS
    json.loads(path.read_text(encoding="utf-8"))


def test_restore_rejects_other_json():
    with pytest.raises(ValueError):
        TauRuntime.restore({"state": {}})


def test_concurrent_commands_are_all_recorded(nominal):
    rt = rt_with_root(nominal, enforce_flow=False)

    def worker(i):
        for j in range(50):
            rt.execute("PULSE_APEX", {"pulse_strength": i + j / 100})

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert [h["seq"] for h in rt.history] == list(range(1, 401))
    assert all(h["status"] == SUCCESS for h in rt.history)
    last = rt.history[-1]["payload"]["pulse_strength"]
    assert rt.state.get("apex_engine", "pulse_strength") == last


# Conductor's decision 2026-12-07: diagnostic <-> layer <-> C-rule, checked in CI.
def test_every_c_rule_is_bound_or_listed_with_a_reason():
    from tau_runtime.spec import check_rule_binding, load_spec
    from tau_runtime.validator import RULES
    spec = load_spec()
    bound = {r: d.name for d in spec.diagnostics for r in d.rules}
    assert bound == {"C1": "Core Check", "C2": "Apex Check", "C3": "Harmonic Check", "C4": "Shell Check"}
    assert dict(spec.unbound_rules).keys() == {"C5"}
    check_rule_binding(spec.diagnostics, dict(spec.unbound_rules), RULES)   # does not raise


def test_rule_binding_check_rejects_gaps_and_wrong_layers():
    import pytest
    from tau_runtime.spec import Diagnostic, check_rule_binding
    from tau_runtime.validator import RULES
    ok = (Diagnostic("Core Check", "core", "STABILIZE_CORE", "Core Lockdown", ("C1",)),
          Diagnostic("Apex Check", "apex_engine", "SYNC_APEX", "Apex Freeze", ("C2",)),
          Diagnostic("Harmonic Check", "geometry", "DAMPEN_WAVES", "Harmonic Dampening", ("C3",)),
          Diagnostic("Shell Check", "shell", "SEAL_BOUNDARY", "Shell HardSeal", ("C4",)))
    check_rule_binding(ok, {"C5": "spans two layers"}, RULES)
    with pytest.raises(AssertionError, match="no diagnostic and no recorded reason"):
        check_rule_binding(ok, {}, RULES)                                   # C5 forgotten
    wrong = (Diagnostic("Core Check", "core", "STABILIZE_CORE", "Core Lockdown", ("C1", "C4")),) + ok[1:3]
    with pytest.raises(AssertionError, match="cannot own C4"):
        check_rule_binding(wrong, {"C5": "x"}, RULES)                       # rule on another layer
    with pytest.raises(AssertionError, match="more than one diagnostic"):
        check_rule_binding(ok + (Diagnostic("Extra", "core", "X", "Y", ("C1",)),), {"C5": "x"}, RULES)
    with pytest.raises(AssertionError, match="needs a reason"):
        check_rule_binding(ok, {"C5": ""}, RULES)


def test_override_leaves_checks_diagnostics_and_other_layers_running(nominal):
    rt = rt_with_root(nominal, enforce_flow=False)
    rt.engage_override("Core Lockdown")
    assert rt.execute("CHECK_NUCLEUS")["status"] == SUCCESS                # read-only check
    assert len(rt.run_diagnostics()) == 4                                  # diagnostics
    assert rt.execute("PULSE_APEX", {"pulse_strength": 0.5})["status"] == SUCCESS   # other layer
    assert rt.execute("SPIN_UP", {"spin_rate": 5.0})["status"] == FAILED   # own-layer write

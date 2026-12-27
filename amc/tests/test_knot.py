"""AMC knot: QPE (the first reset) binds with the Einstein Engine and TAU.

Conductor, 26 Dec 2026: "QPE was my first reset on project; this should bind
with Einstein's Engine and AMC." The binding template is PROPOSED; these tests
pin what the template and the conditions C1 to C6 do, not a decision.
"""
import pytest
from conftest import EIGHT_BEATS, EINSTEIN_ORDER, run_beats
from quantum_phoenix import Phoenix
from tau_runtime import SUCCESS

from amc import BLOCKED, AMCKnot, TemplateError, load_template

TEMPLATE = load_template()


# -- the template -------------------------------------------------------------

def test_template_is_proposed_with_three_fingers():
    assert TEMPLATE["status"] == "proposed"
    assert [f["id"] for f in TEMPLATE["fingers"]] == ["qpe", "einstein", "tau"]


def test_template_beats_match_qpe_states():
    from quantum_phoenix import State
    assert TEMPLATE["qpe_order"] == [s.name for s in State]


def test_template_order_matches_the_einstein_engine(parts):
    _, einstein, _ = parts
    assert set(TEMPLATE["einstein_order"]) == set(einstein.operators)
    assert TEMPLATE["einstein_order"] == EINSTEIN_ORDER


def test_only_crown_waits_for_apex():
    assert {op for op, beat in TEMPLATE["unlocks"].items() if beat == "APEX"} == {"CROWN"}
    assert {beat for op, beat in TEMPLATE["unlocks"].items() if op != "CROWN"} == {"ABSOLUTE_ZERO"}


@pytest.mark.parametrize("change, message", [
    (lambda t: t.pop("unlocks"), "no 'unlocks'"),
    (lambda t: t.update(status="maybe"), "status must be"),
    (lambda t: t.update(fingers=t["fingers"][:2]), "three distinct fingers"),
    (lambda t: t.update(fingers=[t["fingers"][0]] * 3), "three distinct fingers"),
    (lambda t: t.update(qpe_order=["MERGE", "MERGE"]), "no repeats"),
    (lambda t: t["unlocks"].pop("CROWN"), "missing ['CROWN']"),
    (lambda t: t["unlocks"].update(BOGUS="APEX"), "unknown ['BOGUS']"),
    (lambda t: t["unlocks"].update(CROWN="NOWHERE"), "not a QPE beat"),
])
def test_bad_templates_are_refused(change, message):
    import copy

    import yaml
    t = copy.deepcopy(TEMPLATE)
    change(t)
    with pytest.raises(TemplateError, match=message.replace("[", r"\[").replace("]", r"\]")):
        load_template(yaml.safe_dump(t))


def test_template_that_does_not_match_the_engine_is_refused(parts):
    import copy
    qpe, einstein, _ = parts
    t = copy.deepcopy(TEMPLATE)
    t["einstein_order"] = EINSTEIN_ORDER[:-1]
    t["unlocks"].pop("CROWN")
    with pytest.raises(TemplateError, match="does not match"):
        AMCKnot(qpe, einstein, t)


# -- conditions ----------------------------------------------------------------

def test_nothing_runs_before_the_fold(parts):
    qpe, einstein, p = parts
    knot = AMCKnot(run_beats(qpe, 6), einstein)          # QPE at DIVIDE
    r = knot.invoke("SPARK", p)
    assert r["status"] == BLOCKED
    assert any(x.startswith("C3 fold formed") for x in r["reasons"])
    assert einstein.tau.completed == set()                 # the Einstein Engine was not called


def test_spark_runs_once_qpe_reaches_absolute_zero(parts):
    qpe, einstein, p = parts
    knot = AMCKnot(run_beats(qpe, 7), einstein)          # ABSOLUTE_ZERO
    assert knot.check("SPARK") == []
    assert knot.invoke("SPARK", p)["status"] == SUCCESS


def test_crown_waits_for_apex(parts):
    qpe, einstein, p = parts
    knot = AMCKnot(run_beats(qpe, 7), einstein)
    for op in EINSTEIN_ORDER[:-1]:
        assert knot.invoke(op, p)["status"] == SUCCESS, op
    r = knot.invoke("CROWN", p)
    assert r["status"] == BLOCKED
    assert any(x.startswith("C4 crown at apex") for x in r["reasons"])
    qpe.step(*EIGHT_BEATS[7])                            # beat 8: APEX
    assert knot.invoke("CROWN", p)["status"] == SUCCESS


def test_operators_run_in_order(parts):
    qpe, einstein, p = parts
    knot = AMCKnot(run_beats(qpe, 8), einstein)
    r = knot.invoke("RISE", p)
    assert r["status"] == BLOCKED
    assert "C5 order: the next operator is SPARK, not RISE" in r["reasons"]


def test_an_operator_runs_once(parts):
    qpe, einstein, p = parts
    knot = AMCKnot(run_beats(qpe, 8), einstein)
    assert knot.invoke("SPARK", p)["status"] == SUCCESS
    assert "C5 order: SPARK has already run" in knot.invoke("SPARK", p)["reasons"]


def test_unknown_operator_is_refused(parts):
    qpe, einstein, p = parts
    r = AMCKnot(run_beats(qpe, 8), einstein).invoke("ORBIT", p)
    assert r["status"] == BLOCKED and "not an Einstein operator" in r["reasons"][0]


class _FakeQPE:
    def __init__(self, history):
        self.history = history
        self.state = history[-1]


def test_run_must_start_at_the_first_reset(parts):
    _, einstein, _ = parts
    knot = AMCKnot(_FakeQPE(["REPLICATE", "DIVIDE", "ABSOLUTE_ZERO"]), einstein)
    assert any(x.startswith("C1 first reset") for x in knot.check("SPARK"))


def test_a_run_may_not_skip_a_beat(parts):
    _, einstein, _ = parts
    knot = AMCKnot(_FakeQPE(["MERGE", "ABSOLUTE_ZERO"]), einstein)   # division skipped: no fold
    assert any("C2 valid run: QPE went MERGE -> ABSOLUTE_ZERO" in x for x in knot.check("SPARK"))


def test_a_run_may_not_go_back(parts):
    _, einstein, _ = parts
    knot = AMCKnot(_FakeQPE(["MERGE", "REPLICATE", "MERGE"]), einstein)
    assert any("C2 valid run" in x for x in knot.check("SPARK"))


def test_a_reset_qpe_blocks_again(parts):
    qpe, einstein, p = parts
    knot = AMCKnot(run_beats(qpe, 8), einstein)
    assert knot.invoke("SPARK", p)["status"] == SUCCESS
    qpe.reset()
    assert any(x.startswith("C3 fold formed") for x in knot.check("RISE"))


def test_an_einstein_failure_is_passed_through_and_not_counted(parts):
    qpe, einstein, _ = parts
    knot = AMCKnot(run_beats(qpe, 8), einstein)
    r = knot.invoke("SPARK", {"INIT_CORE": {"core_integrity": "not a number"}})
    assert r["status"] != SUCCESS and r["status"] != BLOCKED
    assert knot.ran == []
    assert knot.check("SPARK") == []                       # it may be tried again


# -- the knot ------------------------------------------------------------------

def test_the_knot_binds_after_the_full_waltz(parts):
    qpe, einstein, p = parts
    knot = AMCKnot(run_beats(qpe, 8), einstein)
    assert not knot.status()["bound"]
    for op in EINSTEIN_ORDER:
        assert knot.invoke(op, p)["status"] == SUCCESS, op
    s = knot.status()
    assert s["unmet"] == [] and s["bound"] is True
    assert s["fingers"] == ["qpe", "einstein", "tau"]
    assert s["qpe"][-1] == "APEX" and s["einstein"] == EINSTEIN_ORDER
    assert s["template_status"] == "proposed"


def test_status_says_what_is_missing(parts):
    qpe, einstein, _ = parts
    s = AMCKnot(qpe, einstein).status()
    assert s["bound"] is False
    assert "QPE has not reached APEX" in s["unmet"]
    assert any(x.startswith("Einstein operators not yet run: SPARK") for x in s["unmet"])
    assert any(x.startswith("TAU commands not yet completed") for x in s["unmet"])


def test_status_without_tau(parts):
    class NoTau:
        operators = tuple(EINSTEIN_ORDER)
        tau = None
    s = AMCKnot(run_beats(Phoenix(), 8), NoTau()).status()
    assert "no TAU runtime attached to the Einstein Engine" in s["unmet"]

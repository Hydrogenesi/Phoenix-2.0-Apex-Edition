"""Assertions for the HA_8.1_ Dragon Engine.

These replace the printed verdicts of the older stand-alone scripts
(comprehensive_test_suite.py printed "ALL TESTS PASSED" whatever happened).
Every check here can fail.
"""

import math

import pytest

import dragon_engine as d

GOLDEN_DIGEST = "9e17ead063bcb5f0a008f7b56635d93bc0f87091cc5c26d7af3d85a88bbeb998"


def exp10(deg):
    return math.log10(d.run(deg)["R_m"])


# ── invariants ──────────────────────────────────────────────────────────────

def test_invariants():
    assert (d.G0, d.N, d.Ma) == (1, 3, 2_524_204)
    assert d.DEG_TOTAL == d.DEG_OPERATION + d.DEG_TOTALITY == 71
    assert d.R_MAX_EXP == 36


def test_every_run_reports_the_invariants():
    for deg in range(72):
        s = d.run(deg)
        assert (s["G0"], s["N"], s["Ma"]) == (1, 3, 2_524_204)


# ── the loop ────────────────────────────────────────────────────────────────

def test_loop_closes():
    assert abs(exp10(0) - exp10(71)) < 1e-9
    assert d.run(71)["loop_closed"] is True
    assert not any(d.run(deg)["loop_closed"] for deg in range(71))


def test_seed_starts_at_planck_length():
    assert abs(exp10(0) - math.log10(d.L0)) < 0.01


def test_vessel_wall_at_degree_61():
    assert abs(exp10(61) - d.R_MAX_EXP) < 1e-9


def test_phases():
    assert all(d.run(deg)["phase"] == "FORWARD" for deg in range(62))
    assert all(d.run(deg)["phase"] == "REVERSE" for deg in range(62, 72))


def test_forward_grows_and_reverse_shrinks():
    forward = [exp10(deg) for deg in range(62)]
    reverse = [exp10(deg) for deg in range(61, 72)]
    assert forward == sorted(forward)
    assert reverse == sorted(reverse, reverse=True)


@pytest.mark.parametrize("deg, expected", [(-5, 0.0), (0, 0.0), (71, 71.0), (500, 71.0)])
def test_degree_is_clamped(deg, expected):
    assert d.run(deg)["degree"] == expected


# ── laws ────────────────────────────────────────────────────────────────────

def test_sixteen_laws_every_degree():
    for deg in range(72):
        laws = d.run(deg)["laws"]
        assert len(laws) == 16
        assert len({law["law"] for law in laws}) == 16


@pytest.mark.parametrize("R", [d.L0, 8.41e-16, 1e9, 4.477e26, 1e36])
def test_power_laws(R):
    assert math.isclose(d.law_radius(R)["value"], R / d.L0)
    assert math.isclose(d.law_velocity(R)["value"], 1 / (2 * math.pi * R))
    assert math.isclose(d.law_period(R)["value"], R ** 2)
    assert math.isclose(d.law_pinch(R)["value"], R ** 0.8)
    assert math.isclose(d.law_tension(R)["value"], R ** -1.4)
    assert math.isclose(d.law_energy(R)["value"], R ** -0.4)
    # The exponents agree with each other: R^(-7/5) = R^(-2/5) / R.
    assert math.isclose(d.law_tension(R)["value"], d.law_energy(R)["value"] / R)


def test_invariant_laws():
    assert d.law_mach()["value"] == d.Ma
    assert d.law_knot()["value"] == d.N == 3


@pytest.mark.parametrize("deg, gravity, strong, electroweak, dark", [
    (0, "FORMING", "SEEDING", "POTENTIAL", "SEEDING"),
    (30, "ACTIVE", "LOCKED", "WINDING", "TUBE 2+3"),
    (66, "REVERSING", "REVERSING", "UNWINDING", "RELEASING"),
])
def test_force_states(deg, gravity, strong, electroweak, dark):
    assert d.force_gravity(1.0, deg)["state"] == gravity
    assert d.force_strong(1.0, deg)["state"] == strong
    assert d.force_electroweak(1.0, deg)["state"] == electroweak
    assert d.force_dark(1.0, deg)["state"] == dark


# ── seed-mode, vessel, sigils ───────────────────────────────────────────────

def test_seed_mode_direction():
    assert d.seed_mode(0)["phase"] == "FORWARD"
    assert d.seed_mode(0)["step"] == "Big nucleus (seed)"
    assert d.seed_mode(61)["phase"] == "FORWARD"
    assert d.seed_mode(71)["phase"] == "REVERSE"
    assert d.seed_mode(71)["step"] == "Big nucleus (interior apex)"


def test_sigils():
    assert d.sigil_state(0) == {"▱": False, "⟐": True, "⟒": False}
    assert all(d.sigil_state(deg) == {"▱": True, "⟐": True, "⟒": True} for deg in range(1, 62))
    # On the return the centre sigil holds; ▱ releases before ⟒.
    for deg in range(62, 72):
        s = d.sigil_state(deg)
        assert s["⟐"] is True
        assert not (s["▱"] and not s["⟒"])


def test_vessel_states():
    assert d.vessel_state(0, d.L0).startswith("PLANCK SEED")
    assert d.vessel_state(19, 0).startswith("HYDROGEN ATOM")
    assert d.vessel_state(44, 0).startswith("STELLAR VESSEL")
    assert d.vessel_state(71, 0).startswith("TOTALITY · LOOP CLOSING")


# ── reproducibility ─────────────────────────────────────────────────────────

def test_trace_digest_is_stable():
    assert d.trace_digest() == GOLDEN_DIGEST


def test_trace_covers_the_loop():
    t = d.trace()
    assert len(t) == 72 and t[0]["degree"] == 0 and t[-1]["degree"] == 71


# ── recorded inconsistency (not fixed: the sealed file is the Conductor's) ──

@pytest.mark.known_defect
@pytest.mark.xfail(strict=True, reason="SPLITS degrees disagree with run()'s degree-to-radius map")
def test_split_degrees_match_run():
    """SPLITS puts THE GALAXY at degree 61 and VESSEL WALL at degree 71, but
    run() puts R_max (the vessel wall) at degree 61 and returns to the seed at
    degree 71. So run(61) reports VESSEL WALL and run(71) reports THE SEED.
    Strict xfail: once the Conductor settles which is right and the file is
    updated, this test passes and the marker must be removed."""
    for split in d.SPLITS.values():
        assert d.run(split["deg"])["nearest_split"] == split["name"]

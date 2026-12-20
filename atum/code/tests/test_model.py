"""Checks on the Triad apex-formation model (atum/code/model.py)."""

import pytest

from apex_laws_runner import BASE_PARAMS
from model import apex_dynamics_params, check_persistence, check_reversibility, run_sim


@pytest.fixture
def sim(tmp_path):
    return run_sim(BASE_PARAMS, outdir=str(tmp_path / "runs"))


def test_dynamics_coefficients():
    d = apex_dynamics_params(BASE_PARAMS)
    assert d["growth_rate"] == pytest.approx(0.15 + 0.85 * 0.8)
    assert d["saturation"] == pytest.approx(14.0 * (1 - 0.5 * 0.5))
    assert d["damping"] == pytest.approx(1.0 + 3.0 * 0.2)
    assert d["time_constant"] == pytest.approx(d["damping"] / d["growth_rate"])


def test_dynamics_ignore_mu():
    """Apex Fixed-Point law: the dynamics do not depend on mu."""
    assert apex_dynamics_params(BASE_PARAMS) == apex_dynamics_params({**BASE_PARAMS, "mu": 0.0})


def test_apex_forms_and_rises(sim):
    e = sim["Emax_t"]
    assert len(e) == int(BASE_PARAMS["Tmax"] / BASE_PARAMS["dt"])
    assert e[0] == 0.0 and (e[1:] >= e[:-1]).all()
    assert sim["apex_first_time"] is not None and sim["n_apex_pts"] > 0
    assert not sim["energy_violation"]


def test_stability_band_holds(sim):
    assert check_persistence(sim)["passed"]


def test_apex_survives_mu_drop(sim, tmp_path):
    after = run_sim({**BASE_PARAMS, "mu": 0.0}, outdir=str(tmp_path / "after"))
    r = check_reversibility(sim, after)
    assert r["apex_irreversible"] and r["reverted_points"] == 0


def test_no_apex_when_saturation_below_threshold(tmp_path):
    # chi_out = 1 halves the ceiling to 7, below the apex threshold of 10.
    s = run_sim({**BASE_PARAMS, "chi_out": 1.0, "Tmax": 100.0}, outdir=str(tmp_path))
    assert s["apex_first_time"] is None and s["n_apex_pts"] == 0

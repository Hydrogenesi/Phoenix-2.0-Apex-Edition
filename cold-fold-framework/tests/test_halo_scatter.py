"""Tests of the halo mass scatter study (manifest gate G02). Made-up data only."""

import numpy as np
import pytest

pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from cold_fold_signatures.features import summarize
from scripts.halo_scatter import (
    SELECTIONS,
    draw_population,
    features,
    q_s_shift,
)


def population(scatter, seed=1, selection="mass limit"):
    return draw_population(scatter, SELECTIONS[selection], seed, halos=400_000)


def test_without_scatter_the_inferred_halo_mass_is_the_true_one():
    p = population(0.0)
    assert len(p.log_mass) > 1000
    assert p.inferred_halo == pytest.approx(p.true_halo, abs=1e-6)


def test_the_stellar_masses_have_the_requested_scatter():
    from cold_fold_signatures.features import stellar_mass

    p = draw_population(0.2, lambda z: np.full_like(z, 0.0), 1, halos=100_000)
    residual = p.log_mass - stellar_mass(p.true_halo, p.redshift)
    # Galaxies outside the invertible range are dropped, so look away from it.
    middle = (p.true_halo > 11.3) & (p.true_halo < 13)
    assert np.std(residual[middle]) == pytest.approx(0.2, rel=0.02)


def test_scatter_overestimates_the_halo_mass_of_massive_galaxies():
    # Low-mass halos are far more common, so more scatter up than down.
    p = population(0.2)
    massive = p.log_mass > 11.2
    assert np.median((p.inferred_halo - p.true_halo)[massive]) > 0.1


def test_every_galaxy_passes_the_selection():
    p = population(0.2, selection="distance-dependent limit")
    assert (p.log_mass >= SELECTIONS["distance-dependent limit"](p.redshift)).all()
    assert ((p.redshift >= 0.02) & (p.redshift < 0.10)).all()


def test_equal_scatter_leaves_q_s_at_one():
    mock, survey = (summarize(features(population(0.2, seed))) for seed in (1, 2))
    assert q_s_shift(mock, survey) == pytest.approx(1.0, abs=0.03)


def test_the_signal_is_1_10_without_scatter():
    p = population(0.0)
    null, signal = (summarize(features(p, signal=s)) for s in (False, True))
    assert q_s_shift(null, signal) == pytest.approx(1.10, abs=0.005)


def test_when_size_follows_stellar_mass_lambda_spin_has_no_halo_error():
    p = population(0.2)
    follows = features(p, size_follows="stellar mass")
    assert follows[:, 1] == pytest.approx(p.true_lambda)
    assert features(p)[:, 1].std() > follows[:, 1].std()

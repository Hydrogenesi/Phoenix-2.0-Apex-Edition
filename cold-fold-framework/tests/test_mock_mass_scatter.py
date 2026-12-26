"""Tests of amendment A12: halo mass scatter in the mocks. Made-up data only."""

import numpy as np
import pytest

pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from cold_fold_signatures.features import stellar_mass
from cold_fold_signatures.mock_masses import (
    SCATTER_MODELS,
    mass_offsets,
    mass_scatter,
    mock_stellar_mass,
    q_s_claim,
)


@pytest.mark.parametrize(
    ("model", "halo", "expected"),
    [
        # Main: the table in A12 and 0.070 + 0.071 z, in quadrature, at z = 0.06.
        ("main", 11.1, np.hypot(0.30, 0.07426)),
        ("main", 12.1, np.hypot(0.245, 0.07426)),  # halfway from 11.9 to 12.3
        ("main", 14.9, np.hypot(0.17, 0.07426)),  # constant above the last point
        ("high", 11.1, np.hypot(0.30, 0.16)),
        ("low", 13.0, 0.17),
        ("low", 12.20, 0.17),
        ("low", 11.435, 0.425),  # halfway from 0.17 to 0.68
        ("low", 10.67, 0.68),
        ("low", 10.5, 0.68 + 0.51 * 0.17 / 1.53),  # same slope below
    ],
)
def test_scatter_follows_the_amendment(model, halo, expected):
    assert mass_scatter(halo, 0.06, model) == pytest.approx(expected, abs=1e-9)


def test_the_measurement_error_grows_with_redshift():
    near, far = mass_scatter(12.3, np.array([0.02, 0.10]))
    assert (near, far) == pytest.approx(
        (np.hypot(0.23, 0.07142), np.hypot(0.23, 0.0771))
    )


def test_an_unknown_model_raises():
    with pytest.raises(ValueError, match="medium"):
        mass_scatter(12.0, 0.05, "medium")


def test_mock_masses_scatter_around_the_median_relation():
    halo, z = np.full(200_000, 12.3), np.full(200_000, 0.05)
    offsets = mass_offsets(7, len(halo))
    residual = mock_stellar_mass(halo, z, offsets) - stellar_mass(12.3, 0.05)
    assert np.mean(residual) == pytest.approx(0, abs=0.003)
    assert np.std(residual) == pytest.approx(mass_scatter(12.3, 0.05), rel=0.01)


def test_the_models_share_the_same_random_numbers():
    halo, z = np.linspace(11, 14, 50), np.full(50, 0.05)
    offsets = mass_offsets(7, 50)
    for model in SCATTER_MODELS:
        residual = mock_stellar_mass(halo, z, offsets, model) - stellar_mass(halo, z)
        assert residual / mass_scatter(halo, z, model) == pytest.approx(offsets)


def test_offsets_are_fixed_by_the_mock():
    assert (mass_offsets(7, 10) == mass_offsets(7, 10)).all()
    assert not (mass_offsets(7, 10) == mass_offsets(8, 10)).any()
    assert not (
        mass_offsets("ph003/cone12", 10) == mass_offsets("ph003/cone1", 10)
    ).any()


def test_offsets_of_the_wrong_length_raise():
    with pytest.raises(ValueError, match="one offset"):
        mock_stellar_mass(np.full(3, 12.0), np.full(3, 0.05), np.zeros(1))


@pytest.mark.parametrize(
    ("main", "low", "high", "claimed"),
    [
        (True, True, True, True),
        (True, True, False, True),  # high is reported only
        (True, False, True, False),
        (False, True, True, False),
    ],
)
def test_a_claim_needs_the_main_and_the_low_model(main, low, high, claimed):
    assert q_s_claim({"main": main, "low": low, "high": high}) is claimed


def test_a_claim_needs_all_three_results():
    with pytest.raises(ValueError, match="high"):
        q_s_claim({"main": True, "low": True})

"""Tests of amendment A13: halo masses of satellites in the mocks. Made-up data only."""

import numpy as np
import pytest

pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from cold_fold_signatures.features import stellar_mass
from cold_fold_signatures.mock_masses import (
    draw_satellites,
    mass_scatter,
    subhalo_peak_mass,
)


def everything(log_mass, *_):
    return np.ones(len(log_mass), dtype=bool)


def above_ten(log_mass, *_):
    return log_mass >= 10


def hosts(log_mass, count=1000):
    return np.full(count, log_mass), np.full(count, 0.05)


def published(mu):
    """Rodriguez-Puebla et al. 2016, Eq. for N_sub with the M_peak parameters."""
    return (mu / 0.042) ** -0.749 * np.exp(-((mu / 0.199) ** 1.088))


def test_peak_masses_follow_the_published_function():
    uniform = (np.arange(100_000) + 0.5) / 100_000
    peak = subhalo_peak_mass(np.full(100_000, 13.5), uniform)
    low, high = published(1e-3), published(1.0)
    for mu in (0.003, 0.01, 0.05, 0.2, 0.5):
        expected = (published(mu) - high) / (low - high)
        assert np.mean(peak > 13.5 + np.log10(mu)) == pytest.approx(expected, abs=1e-4)


def test_peak_masses_stay_between_the_limit_and_the_host():
    ends = subhalo_peak_mass(np.array([12.0, 12.0]), np.array([0.0, 1.0]))
    assert ends == pytest.approx([12.0, 10.5], abs=1e-6)


def test_every_satellite_kept_passes_the_selection():
    result = draw_satellites(*hosts(13.5), above_ten, mock=1)
    assert result.kept.all()
    assert result.dropped == 0
    assert (result.log_stellar_mass >= 10).all()
    assert (result.log_peak_mass < 13.5).all()


def test_the_selection_keeps_the_conditional_distribution():
    # Redrawing must give what plain draws give once the failures are removed.
    host, z = hosts(13.5, 100_000)
    redrawn = draw_satellites(host, z, above_ten, mock=1)
    plain = draw_satellites(host, z, everything, mock=2)
    passed = plain.log_stellar_mass >= 10
    for values in ("log_peak_mass", "log_stellar_mass"):
        a = getattr(redrawn, values)
        b = getattr(plain, values)[passed]
        # Within 5 standard errors.
        error = np.hypot(a.std() / len(a) ** 0.5, b.std() / len(b) ** 0.5)
        assert abs(a.mean() - b.mean()) < 5 * error


def test_stellar_masses_scatter_around_the_satellites_own_mass():
    result = draw_satellites(*hosts(13.5, 100_000), everything, mock=3)
    peak = result.log_peak_mass
    residual = result.log_stellar_mass - stellar_mass(peak, 0.05)
    assert np.std(residual / mass_scatter(peak, 0.05)) == pytest.approx(1, rel=0.01)


def test_a_satellite_that_never_passes_is_dropped_and_counted():
    host = np.array([14.5, 11.0])
    result = draw_satellites(
        host, np.full(2, 0.05), lambda m, *_: m >= 11.5, mock=1, model="main"
    )
    assert result.kept.tolist() == [True, False]
    assert result.dropped == 1
    assert np.isnan(result.log_stellar_mass[1])
    assert np.isnan(result.log_peak_mass[1])


def test_a_host_below_the_mass_limit_has_no_satellites():
    result = draw_satellites(*hosts(10.4, 2), everything, mock=1)
    assert result.dropped == 2


def test_draws_are_fixed_by_the_mock():
    first, again, other = (
        draw_satellites(*hosts(13.0, 20), above_ten, mock=mock) for mock in (4, 4, 5)
    )
    assert (first.log_peak_mass == again.log_peak_mass).all()
    assert not (first.log_peak_mass == other.log_peak_mass).any()


def test_the_models_share_the_same_random_numbers():
    main, low = (
        draw_satellites(*hosts(13.0, 20), everything, mock=4, model=model)
        for model in ("main", "low")
    )
    assert (main.log_peak_mass == low.log_peak_mass).all()
    assert not (main.log_stellar_mass == low.log_stellar_mass).any()


def test_a_dropped_neighbour_does_not_change_other_satellites():
    z = np.full(2, 0.05)
    a = draw_satellites(np.array([13.0, 10.0]), z, above_ten, mock=4)
    b = draw_satellites(np.array([13.0, 13.0]), z, above_ten, mock=4)
    assert a.log_peak_mass[0] == b.log_peak_mass[0]

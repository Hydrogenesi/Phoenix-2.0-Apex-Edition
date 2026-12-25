"""Tests of amendment A15: spiral selection for Q_s. Made-up data only."""

import numpy as np
import pytest

pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from cold_fold_signatures.mock_photometry import absolute_r, apparent_r
from cold_fold_signatures.spirals import (
    count_spirals,
    fit_excess_removal,
    is_spiral,
    model_reproduces_catalogue,
)

# ---------------------------------------------------------------- definition


def test_a_spiral_must_reach_all_three_cutoffs():
    featured = [0.430, 0.429, 0.9, 0.9, np.nan]
    not_edge_on = [0.715, 0.9, 0.714, 0.9, 0.9]
    arms = [0.619, 0.9, 0.9, 0.618, 0.9]
    assert is_spiral(featured, not_edge_on, arms).tolist() == [True] + [False] * 4


# ---------------------------------------------------------------- model check


def votes(count=1000, seed=0):
    return np.random.default_rng(seed).random((count, 3))


def test_a_model_close_to_the_catalogue_passes():
    catalogue = votes()
    assert model_reproduces_catalogue(catalogue + 0.05, catalogue, np.full(1000, 0.12))


@pytest.mark.parametrize("fraction", [0, 1, 2])
def test_one_poor_fraction_fails_the_model(fraction):
    catalogue = votes()
    model = catalogue.copy()
    model[:, fraction] += 0.06
    assert not model_reproduces_catalogue(model, catalogue, np.full(1000, 0.12))


@pytest.mark.parametrize("z", [0.02, 0.05, 0.0999])
def test_the_model_check_refuses_survey_galaxies(z):
    redshift = np.full(1000, 0.12)
    redshift[7] = z
    with pytest.raises(ValueError, match="outside"):
        model_reproduces_catalogue(votes(), votes(), redshift)


def test_the_model_check_needs_a_full_and_finite_sample():
    with pytest.raises(ValueError, match="1000"):
        model_reproduces_catalogue(votes(999), votes(999), np.full(999, 0.12))
    bad = votes()
    bad[0, 0] = np.nan
    with pytest.raises(ValueError, match="finite"):
        model_reproduces_catalogue(bad, votes(), np.full(1000, 0.12))


# ---------------------------------------------------------------- magnitudes


def test_absolute_magnitude_undoes_the_apparent_one():
    z = np.array([0.02, 0.06, 0.099])
    r = apparent_r(-20.3, -21.0, z)
    # The observed colour is not returned, so scan for the one that fits.
    colours = np.linspace(0.6, 1.1, 5001)
    recovered = [absolute_r(ri + colours, ri, zi) for ri, zi in zip(r, z, strict=True)]
    assert all(abs(values + 21.0).min() < 1e-3 for values in recovered)


# ---------------------------------------------------------------- excess spirals


def galaxies(share, count=40_000, seed=0, magnitude=-21.1, z=0.05):
    rng = np.random.default_rng(seed)
    return np.full(count, magnitude), np.full(count, z), rng.random(count) < share


def removal(survey_share, mock_share):
    survey = count_spirals(*galaxies(survey_share, seed=1))
    mocks = {i: count_spirals(*galaxies(mock_share, seed=i + 1)) for i in (1, 2)}
    return fit_excess_removal(survey, mocks)


def test_the_spiral_share_comes_down_to_the_survey_share():
    m, z, spiral = galaxies(0.5, seed=9)
    kept = removal(0.2, 0.5).keep(m, z, spiral, mock=9)
    assert kept.mean() == pytest.approx(0.2, abs=0.01)
    assert not kept[~spiral].any()


def test_too_few_spirals_are_reported_and_none_are_added():
    fit = removal(0.6, 0.5)
    m, z, spiral = galaxies(0.5, seed=9)
    assert (fit.keep(m, z, spiral, mock=9) == spiral).all()
    assert fit.shortfall.max() == pytest.approx(0.1, abs=0.01)
    assert np.count_nonzero(fit.shortfall) == 1


def test_brightness_and_redshift_bins_are_independent():
    def two_groups(shares, seed):
        parts = [
            galaxies(shares[0], seed=seed),
            galaxies(shares[1], seed=seed + 50, magnitude=-21.4),
            galaxies(shares[2], seed=seed + 90, z=0.07),
        ]
        return tuple(np.concatenate(column) for column in zip(*parts, strict=True))

    fit = fit_excess_removal(
        count_spirals(*two_groups((0.1, 0.3, 0.5), 1)),
        {1: count_spirals(*two_groups((0.5, 0.5, 0.5), 2))},
    )
    m, z, spiral = two_groups((0.5, 0.5, 0.5), 3)
    kept = fit.keep(m, z, spiral, mock=3).reshape(3, -1).mean(axis=1)
    assert kept == pytest.approx([0.1, 0.3, 0.5], abs=0.015)


def test_a_bin_without_survey_galaxies_is_left_alone_and_reported():
    fit = removal(0.2, 0.5)
    m, z, spiral = galaxies(0.5, count=100, magnitude=-23.0)
    assert (fit.keep(m, z, spiral, mock=1) == spiral).all()
    empty = {1: count_spirals(*galaxies(0.5, magnitude=-23.0))}
    survey = count_spirals(*galaxies(0.2))
    assert fit_excess_removal(survey, empty).unchecked == 40_000
    assert fit.unchecked == 0


def test_removals_are_fixed_by_the_mock():
    fit = removal(0.2, 0.5)
    sample = galaxies(0.5, seed=9)
    first, again, other = (fit.keep(*sample, mock=mock) for mock in (4, 4, 5))
    assert (first == again).all()
    assert (first != other).any()


@pytest.mark.parametrize("key", [5001, "ph010/cone1", "ph020/cone1", "survey"])
def test_only_reference_mocks_set_the_removal(key):
    counts = count_spirals(*galaxies(0.5))
    with pytest.raises(ValueError, match="reference"):
        fit_excess_removal(counts, {key: counts})


def test_galaxies_outside_the_survey_redshifts_are_refused():
    with pytest.raises(ValueError, match="redshift"):
        count_spirals(*galaxies(0.5, z=0.10))

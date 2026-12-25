"""Tests of amendment A14: mass floor, mock halo masses and magnitudes. Made-up data only."""

import numpy as np
import pytest

pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from cold_fold_signatures.features import COSMOLOGY, q_s_feature_sample
from cold_fold_signatures.mock_halos import (
    count_halos,
    fit_halo_mass_map,
    v6_allows_fast_mocks,
)
from cold_fold_signatures.mock_masses import draw_satellites
from cold_fold_signatures.mock_photometry import (
    MAGNITUDE_LIMIT,
    TngGalaxies,
    apparent_r,
    k_corrections,
    nanomaggies,
)
from cold_fold_signatures.shapes import ShapeResult, ShapeStatus

# ---------------------------------------------------------------- mass floor


def test_only_galaxies_at_or_above_the_floor_enter_q_s():
    shape = ShapeResult(ShapeStatus.OK, e=0.5, r_e_arcsec=3.0, c=2.5)
    sample = q_s_feature_sample([shape] * 4, [9.99, 10.0, 11.0, np.nan], [0.05] * 4)
    assert sample.features[:, 0].tolist() == [10.0, 11.0]
    assert sample.excluded == {"below_mass_floor": 1, "no_mass": 1}


# ---------------------------------------------------------------- halo masses


def halos(count, seed, shift=0.0):
    """A falling mass function from 10^11 up, so shift is the answer to recover."""
    return 11 + shift + np.random.default_rng(seed).exponential(0.45, count)


def example_map(shift=0.15):
    fast = {i: count_halos(halos(20_000, i)) for i in (5001, 5002, 5003)}
    base = {f"ph00{i}": count_halos(halos(200_000, i, shift)) for i in range(3)}
    return fit_halo_mass_map(fast, base, fast_volume=1.0, base_volume=10.0)


def test_the_map_recovers_a_known_mass_difference():
    masses = np.array([11.3, 11.6, 12.0, 12.8])
    assert example_map()(masses) == pytest.approx(masses + 0.15, abs=0.02)


def test_the_map_never_reverses_the_order_of_halos():
    mapped = example_map()(np.linspace(11.1, 17, 2000))
    assert (np.diff(mapped) >= 0).all()


def test_halos_smaller_than_any_seen_get_no_mass():
    assert np.isnan(example_map()(np.array([10.8]))).all()


@pytest.mark.parametrize(
    "fast_key, base_key", [(5001, "ph020"), (1, "ph000"), (5001, "survey")]
)
def test_the_map_refuses_held_out_and_other_data(fast_key, base_key):
    counts = count_halos(halos(1000, 1))
    with pytest.raises(ValueError, match="may not"):
        fit_halo_mass_map({fast_key: counts}, {base_key: counts})


def test_fast_mocks_need_v6_in_every_bin_from_the_limit_up():
    bins = {(11.0, 11.5): False, (11.5, 12.0): True, (12.0, 15.0): True}
    assert v6_allows_fast_mocks(bins)
    assert not v6_allows_fast_mocks(bins | {(12.0, 15.0): False})
    assert not v6_allows_fast_mocks(
        bins | {(11.0, 11.6): False}
    )  # reaches past the limit


@pytest.mark.parametrize(
    "bins",
    [{}, {(12.0, 15.0): True}, {(11.5, 12.0): True, (12.5, 15.0): True}],
)
def test_an_untested_mass_range_does_not_count_as_a_pass(bins):
    assert not v6_allows_fast_mocks(bins)


# ---------------------------------------------------------------- magnitudes


def test_k_corrections_match_the_published_tables():
    # Sums by hand from Tables A2 and A3 at z = 0.1: g at colour 0, r at colour 1.
    assert k_corrections(0.1, 0.0)[0] == pytest.approx(-0.06269226, abs=1e-8)
    assert k_corrections(0.1, 1.0)[1] == pytest.approx(0.12600764, abs=1e-8)


def test_k_corrections_vanish_at_redshift_zero():
    assert np.array(k_corrections(0.0, 0.7)).tolist() == [0.0, 0.0]


def test_apparent_magnitude_is_distance_modulus_plus_k_correction():
    z = np.array([0.02, 0.06, 0.099])
    r = apparent_r(np.full(3, -20.3), np.full(3, -21.0), z)
    k = r + 21.0 - COSMOLOGY.distmod(z).value
    assert (k > 0).all() and (k < 0.15).all()


def test_the_correction_uses_the_colour_that_is_observed():
    z = 0.099
    r = apparent_r(-20.3, -21.0, z)
    k_r = r + 21.0 - COSMOLOGY.distmod(z).value
    observed = np.linspace(0.6, 1.1, 5001)
    k_g_table, k_r_table = k_corrections(z, observed)
    # The one observed colour that is consistent with the rest-frame colour of 0.7.
    best = np.argmin(abs(observed - k_g_table + k_r_table - 0.7))
    assert observed[best] > 0.75
    assert k_r == pytest.approx(k_r_table[best], abs=1e-4)


def test_flux_of_a_magnitude_in_nanomaggies():
    assert nanomaggies(np.array([22.5, 20.0])) == pytest.approx([1, 10])


# ---------------------------------------------------------------- TNG match


def tng(count=5000, seed=0):
    rng = np.random.default_rng(seed)
    peak = rng.uniform(11.0, 13.0, count)
    mass = peak - 1.8 + rng.normal(0, 0.2, count)
    absolute_r = -21 - 2.5 * (mass - 10.5) + rng.normal(0, 0.2, count)
    return TngGalaxies(mass, peak, absolute_r + 0.7, absolute_r)


def test_matches_lie_within_both_widths():
    galaxies = tng()
    rng = np.random.default_rng(1)
    peak = rng.uniform(11.5, 12.5, 300)
    mass = peak - 1.8
    index = galaxies.match(mass, peak, rng.random(300))
    assert (abs(galaxies.log_stellar_mass[index] - mass) <= 0.1).all()
    assert (abs(galaxies.log_peak_mass[index] - peak) <= 0.2).all()


def test_every_galaxy_within_the_widths_can_be_drawn():
    galaxies = TngGalaxies(
        *np.array([[10.0 + 0.005 * i, 12, -20, -21] for i in range(30)]).T
    )
    n = 2000
    index = galaxies.match(np.full(n, 10.0), np.full(n, 12.0), (np.arange(n) + 0.5) / n)
    # 10.10 itself sits on the edge of the width, where rounding decides.
    counts = np.bincount(index, minlength=30)
    assert (counts[:20] > 0).all() and (counts[21:] == 0).all()
    assert counts[:20].max() - counts[:20].min() <= 1


def test_too_few_nearby_uses_the_ten_nearest():
    galaxies = TngGalaxies(
        *np.array([[10.0 + 0.2 * i, 12, -20, -21] for i in range(30)]).T
    )
    n = 1000
    index = galaxies.match(np.full(n, 10.0), np.full(n, 12.0), (np.arange(n) + 0.5) / n)
    assert sorted(set(index.tolist())) == list(range(10))


def test_nearest_distance_uses_the_two_widths_as_units():
    # 0.15 dex in halo mass is nearer than 0.12 dex in stellar mass.
    rows = [[10.0, 12.35, -20, -21]] * 10 + [[10.2, 12.0, -20, -21]] * 10
    index = TngGalaxies(*np.array(rows).T).match(
        np.zeros(50) + 10, np.zeros(50) + 12, np.linspace(0, 0.99, 50)
    )
    assert index.max() < 10


def test_brightness_is_shifted_by_the_mass_difference():
    galaxies = TngGalaxies(*np.array([[10.5, 12.0, -20.3, -21.0]] * 10).T)
    z = np.full(2, 0.05)
    r = galaxies.r_magnitude(np.zeros(2, int), np.array([10.5, 10.6]), z)
    assert r[0] == pytest.approx(apparent_r(-20.3, -21.0, z)[0])
    assert r[0] - r[1] == pytest.approx(0.25)


def test_a_catalogue_must_be_usable():
    with pytest.raises(ValueError, match="at least 10"):
        TngGalaxies(*np.ones((4, 9)))
    with pytest.raises(ValueError, match="finite"):
        TngGalaxies(*np.full((4, 20), np.nan))


# ---------------------------------------------------------------- together


def test_satellites_are_redrawn_until_bright_enough_with_their_own_match():
    galaxies = tng()
    host, z = np.full(300, 13.5), np.full(300, 0.09)

    def passes(mass, z, peak, number):
        index = galaxies.match(mass, peak, number)
        return galaxies.r_magnitude(index, mass, z) < MAGNITUDE_LIMIT

    result = draw_satellites(host, z, passes, mock=1)
    assert result.kept.all()
    index = galaxies.match(
        result.log_stellar_mass, result.log_peak_mass, result.match_number
    )
    assert (
        galaxies.r_magnitude(index, result.log_stellar_mass, z) < MAGNITUDE_LIMIT
    ).all()

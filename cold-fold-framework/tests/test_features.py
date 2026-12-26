"""Tests of the Q_s features and the Q_s run over mocks (blocker B06). Made-up data only."""

import math

import numpy as np
import pytest

pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from cold_fold_signatures import statistics as stats  # noqa: E402
from cold_fold_signatures.features import (  # noqa: E402
    Sample,
    angular_size_kpc,
    halo_mass,
    q_s_feature_sample,
    q_s_over_mocks,
    stellar_mass,
    summarize,
    virial_radius_kpc,
)
from cold_fold_signatures.shapes import ShapeResult, ShapeStatus  # noqa: E402


def shape(e=0.6, r_e=5.0, c=2.5):
    return ShapeResult(ShapeStatus.OK, e=e, r_e_arcsec=r_e, c=c)


# --- Halo mass and radius ----------------------------------------------------


@pytest.mark.parametrize(
    ("z", "halo", "stellar"),
    [
        # Printed by the UniverseMachine authors' gen_smhm.py for this fit.
        (0.02, 10.5, 7.564969), (0.02, 12.0, 10.347493), (0.02, 14.0, 11.538962),
        (0.10, 11.5, 9.521289), (0.10, 13.0, 10.997512), (0.10, 14.45, 11.744680),
    ],
)  # fmt: skip
def test_stellar_mass_matches_the_published_script(z, halo, stellar):
    assert stellar_mass(halo, z) == pytest.approx(stellar, abs=2e-6)


def test_halo_mass_inverts_the_relation():
    halo = np.linspace(10.6, 14.9, 50)
    z = np.linspace(0.02, 0.0999, 50)
    assert halo_mass(stellar_mass(halo, z), z) == pytest.approx(halo, abs=1e-6)


def test_halo_mass_outside_the_fitted_range_is_nan():
    assert np.isnan(halo_mass(np.array([5.0, 13.5, np.nan]), 0.05)).all()


def test_virial_radius_encloses_the_bryan_norman_density():
    # At z = 0: 18 pi^2 + 82 x - 39 x^2 times the critical density, x = Om - 1.
    x = 0.315192 - 1
    contrast = 18 * math.pi**2 + 82 * x - 39 * x**2
    critical = 2.77536627e11 * 0.6736**2  # Msun / Mpc^3
    expected = (3e12 / (4 * math.pi * contrast * critical)) ** (1 / 3) * 1000
    assert virial_radius_kpc(12.0, 0.0) == pytest.approx(expected, rel=1e-4)
    assert 200 < expected < 300


def test_virial_radius_grows_as_the_cube_root_of_mass():
    assert virial_radius_kpc(15.0, 0.05) == pytest.approx(
        10 * virial_radius_kpc(12.0, 0.05)
    )


def test_angular_size_at_low_redshift():
    # Nearby, D = c z / H0 to first order; corrections are of order z.
    hubble = 299792.458 * 0.001 / 67.36 * 1000  # kpc
    assert angular_size_kpc(1.0, 0.001) == pytest.approx(hubble / 206264.806, rel=2e-3)


# --- Features ----------------------------------------------------------------


def test_features_are_in_the_registered_order():
    sample = q_s_feature_sample([shape()], [10.5], [0.05])
    log_m, lambda_spin, e, c = sample.features[0]
    assert stats.Q_S_FEATURES == ("log_M", "lambda_spin", "e", "c")
    assert (log_m, e, c) == (10.5, 0.6, 2.5)
    expected = angular_size_kpc(5.0, 0.05) / virial_radius_kpc(halo_mass(10.5, 0.05), 0.05)
    assert lambda_spin == pytest.approx(expected)
    assert 0.005 < lambda_spin < 0.05


def test_unusable_galaxies_are_left_out_with_a_reason():
    shapes = [shape(), ShapeResult(ShapeStatus.MASKED), shape(), shape(), shape(), shape()]
    log_mass = [10.5, 10.5, math.nan, 10.5, 10.5, 14.0]
    redshift = [0.05, 0.05, 0.05, 0.019, 0.10, 0.05]
    sample = q_s_feature_sample(shapes, log_mass, redshift)
    assert len(sample.features) == 1
    assert sample.excluded == {
        "masked": 1, "no_mass": 1, "redshift": 2, "mass_out_of_range": 1,
    }  # fmt: skip


def test_the_lower_redshift_limit_is_included():
    assert len(q_s_feature_sample([shape()], [10.5], [0.02]).features) == 1


def test_a_sample_may_be_empty():
    sample = q_s_feature_sample([ShapeResult(ShapeStatus.MASKED)], [10.5], [0.05])
    assert sample.features.shape == (0, 4)


def test_inputs_of_different_length_raise():
    with pytest.raises(ValueError):
        q_s_feature_sample([shape()], [10.5, 10.6], [0.05])


# --- Q_s over mocks ----------------------------------------------------------


def toy_mock(seed, count=1000, scatter=1.0):
    """A made-up mock; scatter scales the spread of every feature."""
    rng = np.random.default_rng(seed)
    centre = np.array([10.5, 0.02, 0.6, 2.6])
    spread = np.array([0.4, 0.006, 0.2, 0.4])
    return centre + scatter * spread * rng.normal(size=(count, 4))


def test_summaries_give_the_same_q_s_as_the_galaxy_level_functions():
    reference = {i: toy_mock(i, count=200 + i) for i in range(1, 6)}
    calibration = {i: toy_mock(i, count=300) for i in range(5001, 5004)}
    pooled = np.concatenate(list(reference.values()))
    constants = stats.standardization_constants(pooled)
    trace = stats.reference_covariance_trace(
        [stats.standardize(mock, constants) for mock in reference.values()]
    )
    expected = [
        stats.secretion_covariance_ratio(trace, stats.standardize(mock, constants))
        for mock in calibration.values()
    ]
    summaries = {i: summarize(m) for i, m in (reference | calibration).items()}
    result = q_s_over_mocks(summaries, min_galaxies=200)
    assert list(result.q_s) == list(calibration)
    assert list(result.q_s.values()) == pytest.approx(expected, rel=1e-12)
    assert result.reference.constants.means == pytest.approx(constants.means)
    assert result.reference.constants.scales == pytest.approx(constants.scales)


def test_the_null_is_centred_on_one_and_a_known_signal_is_recovered():
    indices = [*range(1, 101), *range(5001, 5101)]
    result = q_s_over_mocks({i: summarize(toy_mock(i)) for i in indices})
    null = np.array(list(result.q_s.values()))
    assert np.median(null) == pytest.approx(1.0, abs=0.01)
    # Prereg F6: an injected signal must be recovered within 10%.
    signal = [
        result.reference.q_s(summarize(toy_mock(seed, scatter=1.10**-0.5)))
        for seed in range(20000, 20050)
    ]
    assert np.median(signal) == pytest.approx(1.10, rel=0.02)
    assert stats.empirical_p_value(np.median(signal), null, "upper") < 0.02


def test_the_fallback_splits_by_phase():
    phases = [f"ph{n:03d}" for n in (0, 9, 10, 19)]
    keys = [f"{phase}/cone{k}" for phase in phases for k in range(2)]
    result = q_s_over_mocks({k: summarize(toy_mock(i)) for i, k in enumerate(keys)})
    assert list(result.q_s) == ["ph010/cone0", "ph010/cone1", "ph019/cone0", "ph019/cone1"]


@pytest.mark.parametrize("bad", [0, 10001, "ph020/cone0", "survey"])
def test_only_reference_and_calibration_mocks_are_accepted(bad):
    # ph020-ph024 are held out, and the survey must stay blinded.
    keys = [1, 5001] if isinstance(bad, int) else ["ph000/a", "ph010/a"]
    summaries = {key: summarize(toy_mock(1)) for key in [*keys, bad]}
    with pytest.raises(ValueError):
        q_s_over_mocks(summaries)


def test_fast_and_fallback_mocks_cannot_be_mixed():
    summaries = {key: summarize(toy_mock(1)) for key in (1, "ph010/a")}
    with pytest.raises(ValueError, match="mix"):
        q_s_over_mocks(summaries)


def test_a_mock_with_too_few_galaxies_is_set_aside_and_reported():
    summaries = {i: summarize(toy_mock(i)) for i in (1, 2, 5001)}
    summaries[5002] = summarize(toy_mock(3, count=999))
    result = q_s_over_mocks(summaries)
    assert result.too_few == (5002,)
    assert list(result.q_s) == [5001]


def test_the_order_of_mocks_does_not_change_the_result():
    summaries = {i: summarize(toy_mock(i)) for i in (1, 2, 3, 5001, 5002)}
    backwards = dict(reversed(summaries.items()))
    assert q_s_over_mocks(backwards).q_s == q_s_over_mocks(summaries).q_s


def test_summarize_accepts_a_sample():
    sample = Sample(toy_mock(1), {})
    assert summarize(sample.features).count == 1000

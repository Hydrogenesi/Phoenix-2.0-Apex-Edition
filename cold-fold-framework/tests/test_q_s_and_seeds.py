"""Tests for the covariance-ratio Q_s and SHA-256 seed derivation (prereg Draft v0.1)."""

import hashlib
import math

import pytest

from cold_fold_signatures import (
    CALIBRATION_MOCK_INDICES,
    FALLBACK_CALIBRATION_PHASES,
    FALLBACK_REFERENCE_PHASES,
    REFERENCE_MOCK_INDICES,
    check_reference_calibration_split,
    covariance_trace,
    derive_seed,
    q_s_sample_class,
    reference_covariance_trace,
    secretion_covariance_ratio,
    standardization_constants,
    standardize,
)

MASTER_SEED = 20261203


# --- Seeds -----------------------------------------------------------------


def test_seed_is_sha256_of_master_and_label():
    # First 8 bytes, big-endian, of SHA-256(b"20261203:mock-1").
    assert derive_seed(MASTER_SEED, "mock-1") == 15541232155341778791


def test_seed_is_no_longer_blake2b():
    blake = int.from_bytes(
        hashlib.blake2b(b"20261203:mock-1", digest_size=8).digest(), "big"
    )
    assert derive_seed(MASTER_SEED, "mock-1") != blake


def test_seeds_are_stable_stream_specific_and_64_bit():
    seeds = {derive_seed(MASTER_SEED, f"mock-{i}") for i in range(1, 1001)}
    assert len(seeds) == 1000
    assert all(0 <= seed < 2**64 for seed in seeds)
    first = derive_seed(MASTER_SEED, "mock-7")
    again = derive_seed(MASTER_SEED, "mock-7")
    assert first == again


@pytest.mark.parametrize(
    ("master", "label", "error"),
    [(-1, "x", ValueError), (True, "x", TypeError), (1.0, "x", TypeError), (1, " ", ValueError)],
)
def test_seed_rejects_bad_input(master, label, error):
    with pytest.raises(error):
        derive_seed(master, label)


# --- Reference / calibration split ----------------------------------------


def test_mock_partition_is_even_and_disjoint():
    assert len(REFERENCE_MOCK_INDICES) == 5000
    assert len(CALIBRATION_MOCK_INDICES) == 5000
    assert REFERENCE_MOCK_INDICES[0] == 1
    assert REFERENCE_MOCK_INDICES[-1] == 5000
    assert CALIBRATION_MOCK_INDICES[0] == 5001
    assert CALIBRATION_MOCK_INDICES[-1] == 10000
    check_reference_calibration_split(REFERENCE_MOCK_INDICES, CALIBRATION_MOCK_INDICES)


def test_fallback_phase_split_matches_prereg():
    assert FALLBACK_REFERENCE_PHASES == tuple(f"ph{n:03d}" for n in range(10))
    assert FALLBACK_CALIBRATION_PHASES == tuple(f"ph{n:03d}" for n in range(10, 20))
    check_reference_calibration_split(FALLBACK_REFERENCE_PHASES, FALLBACK_CALIBRATION_PHASES)


def test_split_check_rejects_overlap():
    with pytest.raises(ValueError, match="overlap"):
        check_reference_calibration_split(["ph000", "ph009"], ["ph009", "ph010"])


# --- Q_s -------------------------------------------------------------------


def _rows(*columns):
    return list(zip(*columns))


def test_standardization_uses_reference_mean_and_sample_sd():
    reference = _rows([1, 2, 3], [10, 20, 30], [0.1, 0.2, 0.3], [2, 4, 6])
    constants = standardization_constants(reference)
    assert constants.means == pytest.approx((2, 20, 0.2, 4))
    assert constants.scales == pytest.approx((1, 10, 0.1, 2))
    assert standardize([(3, 10, 0.2, 6)], constants)[0] == pytest.approx((1, -1, 0, 1))


def test_survey_is_standardized_with_reference_constants_not_its_own():
    constants = standardization_constants(_rows([0, 2], [0, 2], [0, 2], [0, 2]))
    survey = _rows([10, 14], [10, 14], [10, 14], [10, 14])
    # Survey spread is 2x the reference spread in raw units, so after the
    # reference constants are applied each feature variance is 4x.
    assert covariance_trace(standardize(survey, constants)) == pytest.approx(
        4 * covariance_trace(standardize(_rows([0, 2], [0, 2], [0, 2], [0, 2]), constants))
    )


def test_covariance_trace_is_sum_of_sample_variances():
    rows = _rows([1, 2, 3, 4], [0, 0, 0, 0], [2, 2, 4, 4], [1, 3, 5, 7])
    expected = (5 / 3) + 0 + (4 / 3) + (20 / 3)
    assert covariance_trace(rows) == pytest.approx(expected)


def test_q_s_is_mock_trace_over_observed_trace():
    observed = _rows([1, -1], [1, -1], [1, -1], [1, -1])  # each variance 2, trace 8
    assert secretion_covariance_ratio(10.0, observed) == pytest.approx(10 / 8)


def test_q_s_equals_one_when_survey_scatters_like_reference():
    mock = _rows([1, -1, 0], [0, 1, -1], [-1, 0, 1], [1, 1, -2])
    ref_trace = reference_covariance_trace([mock, mock])
    assert secretion_covariance_ratio(ref_trace, mock) == pytest.approx(1.0)


def test_q_s_above_one_when_survey_scatters_less():
    mock = _rows([2, -2], [2, -2], [2, -2], [2, -2])
    survey = _rows([1, -1], [1, -1], [1, -1], [1, -1])
    q_s = secretion_covariance_ratio(reference_covariance_trace([mock]), survey)
    assert q_s == pytest.approx(4.0)
    assert q_s >= 1.10  # prereg smallest effect of interest


def test_reference_trace_averages_per_mock_traces():
    a = _rows([1, -1], [1, -1], [1, -1], [1, -1])  # trace 8
    b = _rows([2, -2], [2, -2], [2, -2], [2, -2])  # trace 32
    assert reference_covariance_trace([a, b]) == pytest.approx(20.0)


def test_q_s_not_evaluable_when_observed_trace_is_zero():
    flat = _rows([1, 1], [2, 2], [3, 3], [4, 4])
    with pytest.raises(ValueError, match="Not evaluable"):
        secretion_covariance_ratio(1.0, flat)


def test_q_s_requires_exactly_four_features():
    with pytest.raises(ValueError, match="4 features"):
        covariance_trace([(1, 2, 3), (4, 5, 6)])


@pytest.mark.parametrize(
    ("count", "expected"),
    [(0, "not evaluable"), (199, "not evaluable"), (200, "exploratory"),
     (999, "exploratory"), (1000, "confirmatory")],
)
def test_q_s_sparse_data_limits(count, expected):
    assert q_s_sample_class(count) == expected


def test_q_s_reference_and_survey_end_to_end_is_deterministic():
    import random

    rng = random.Random(derive_seed(MASTER_SEED, "test-qs"))
    ref_mocks = [
        [tuple(rng.gauss(0, 1) for _ in range(4)) for _ in range(300)] for _ in range(5)
    ]
    constants = standardization_constants([g for mock in ref_mocks for g in mock])
    ref_trace = reference_covariance_trace([standardize(m, constants) for m in ref_mocks])
    survey = [tuple(rng.gauss(0, 0.9) for _ in range(4)) for _ in range(1000)]
    q_s = secretion_covariance_ratio(ref_trace, standardize(survey, constants))
    assert math.isfinite(q_s)
    assert q_s > 1.0

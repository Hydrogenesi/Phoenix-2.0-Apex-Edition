import pytest

from cold_fold_signatures import (
    boundary_statistic,
    correlation_discrepancy,
    derive_seed,
    empirical_p_value,
    handedness_statistic,
    holm_bonferroni,
)


def test_handedness_is_antisymmetric_under_mirror_flip():
    assert handedness_statistic(60, 40) == 0.2
    assert handedness_statistic(40, 60) == -0.2


@pytest.mark.parametrize(
    ("right", "left", "error"),
    [(0, 0, ValueError), (-1, 2, ValueError), (1.5, 2, TypeError)],
)
def test_handedness_rejects_invalid_counts(right, left, error):
    with pytest.raises(error):
        handedness_statistic(right, left)


def test_boundary_statistic_selects_steepest_fitted_slope():
    assert boundary_statistic([-1.0, -2.2, -1.7]) == -2.2


def test_correlation_discrepancy_sums_each_off_diagonal_entry():
    observed = [[1.0, 0.5], [0.5, 1.0]]
    reference = [[1.0, 0.0], [0.0, 1.0]]

    assert correlation_discrepancy(observed, reference) == 0.5


def test_correlation_discrepancy_rejects_non_correlation_matrices():
    with pytest.raises(ValueError, match="symmetric"):
        correlation_discrepancy([[1.0, 0.5], [0.4, 1.0]], [[1.0, 0.0], [0.0, 1.0]])


@pytest.mark.parametrize(
    ("alternative", "observed", "expected"),
    [("lower", 1.0, 0.5), ("upper", 3.0, 0.5), ("two-sided", 4.0, 0.25)],
)
def test_empirical_p_value_uses_plus_one_correction(alternative, observed, expected):
    assert empirical_p_value(observed, [1.0, 2.0, 3.0], alternative) == expected


def test_holm_bonferroni_restores_original_order_and_monotonicity():
    assert holm_bonferroni([0.04, 0.01, 0.03]) == pytest.approx(
        [0.06, 0.03, 0.06]
    )


def test_derived_seeds_are_stable_and_stream_specific():
    assert derive_seed(20261203, "mock-1") == derive_seed(20261203, "mock-1")
    assert derive_seed(20261203, "mock-1") != derive_seed(20261203, "mock-2")

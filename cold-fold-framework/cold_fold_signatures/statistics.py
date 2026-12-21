"""Small, deterministic statistical primitives for preregistered tests.

These functions do not implement catalog selection, measurement, mock
generation, or the boundary-profile fitting procedure.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

Alternative = Literal["two-sided", "lower", "upper"]


def handedness_statistic(right: int, left: int) -> float:
    """Return (N_R - N_L) / (N_R + N_L)."""
    if isinstance(right, bool) or isinstance(left, bool):
        raise TypeError("right and left counts must be integers")
    if not isinstance(right, int) or not isinstance(left, int):
        raise TypeError("right and left counts must be integers")
    if right < 0 or left < 0:
        raise ValueError("right and left counts must be non-negative")
    total = right + left
    if total == 0:
        raise ValueError("at least one labelled galaxy is required")
    return (right - left) / total


def boundary_statistic(fitted_log_slopes: Sequence[float]) -> float:
    """Return the steepest fitted d(ln n_gal) / d(ln r) slope.

    The profile-fitting or smoothing algorithm is intentionally upstream:
    it must be frozen separately before confirmatory analysis.
    """
    slopes = _finite_values(fitted_log_slopes, "fitted_log_slopes")
    return min(slopes)


def correlation_discrepancy(
    observed: Sequence[Sequence[float]],
    reference: Sequence[Sequence[float]],
) -> float:
    """Return the squared off-diagonal Frobenius distance between matrices.

    This is ||R_obs - R_mock||_F^2 of the feature correlation matrices, which
    the prereg reports as a secondary analysis beside Q_s (unit diagonals
    cancel, so the off-diagonal sum equals the full Frobenius norm).
    """
    observed_matrix = _correlation_matrix(observed, "observed")
    reference_matrix = _correlation_matrix(reference, "reference")
    if len(observed_matrix) != len(reference_matrix):
        raise ValueError("correlation matrices must have the same dimensions")

    return math.fsum(
        (observed_matrix[row][column] - reference_matrix[row][column]) ** 2
        for row in range(len(observed_matrix))
        for column in range(len(observed_matrix))
        if row != column
    )


def empirical_p_value(
    observed: float,
    simulations: Sequence[float],
    alternative: Alternative,
) -> float:
    """Compute a plus-one Monte Carlo p-value from simulated null statistics.

    For a two-sided test, extremeness is measured from the simulation mean.
    """
    if alternative not in ("two-sided", "lower", "upper"):
        raise ValueError("alternative must be 'two-sided', 'lower', or 'upper'")
    if not math.isfinite(observed):
        raise ValueError("observed statistic must be finite")
    null_values = _finite_values(simulations, "simulations")
    if alternative == "lower":
        extreme = sum(value <= observed for value in null_values)
    elif alternative == "upper":
        extreme = sum(value >= observed for value in null_values)
    else:
        null_mean = math.fsum(null_values) / len(null_values)
        observed_distance = abs(observed - null_mean)
        extreme = sum(abs(value - null_mean) >= observed_distance for value in null_values)
    return (1 + extreme) / (1 + len(null_values))


def holm_bonferroni(p_values: Sequence[float]) -> tuple[float, ...]:
    """Return Holm-adjusted p-values in the original input order."""
    values = _finite_values(p_values, "p_values")
    if any(value < 0 or value > 1 for value in values):
        raise ValueError("p-values must lie between 0 and 1")

    order = sorted(range(len(values)), key=values.__getitem__)
    adjusted = [0.0] * len(values)
    running_max = 0.0
    count = len(values)
    for rank, index in enumerate(order):
        running_max = max(running_max, (count - rank) * values[index])
        adjusted[index] = min(1.0, running_max)
    return tuple(adjusted)


def derive_seed(master_seed: int, label: str) -> int:
    """Derive a stable 64-bit seed for a named random stream.

    The prereg (Draft v0.1, Sampling plan) says every random step "is seeded
    from master seed 20261203 by a SHA-256 derivation for each mock
    realization". The prereg does not give the input serialization or the
    stream labels; this helper keeps the earlier serialization
    ``f"{master_seed}:{label}"`` (UTF-8) and takes the first 8 bytes of the
    SHA-256 digest as an unsigned big-endian integer.
    """
    if isinstance(master_seed, bool) or not isinstance(master_seed, int):
        raise TypeError("master_seed must be an integer")
    if master_seed < 0:
        raise ValueError("master_seed must be non-negative")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("label must be a non-empty string")
    payload = f"{master_seed}:{label}".encode("utf-8")
    digest = hashlib.sha256(payload).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=False)


# Q_s feature order, as in the prereg: (log M, lambda_spin, e, c).
Q_S_FEATURES = ("log_M", "lambda_spin", "e", "c")

# Mock partition (prereg, Mock partition, decided Dec 16, 2026): mocks
# 1-5,000 by seed index are the reference set and fix Sigma_mock once;
# mocks 5,001-10,000 are the calibration set.
REFERENCE_MOCK_INDICES = range(1, 5001)
CALIBRATION_MOCK_INDICES = range(5001, 10001)

# Boxes-only fallback split (prereg A8, B04, approved 18 Dec 2026):
# reference ph000-ph009, calibration ph010-ph019, no phase in both.
FALLBACK_REFERENCE_PHASES = tuple(f"ph{n:03d}" for n in range(0, 10))
FALLBACK_CALIBRATION_PHASES = tuple(f"ph{n:03d}" for n in range(10, 20))


@dataclass(frozen=True)
class StandardizationConstants:
    """Per-feature centre and scale taken from the reference mocks only."""

    means: tuple[float, ...]
    scales: tuple[float, ...]


def check_reference_calibration_split(
    reference_ids: Sequence[object], calibration_ids: Sequence[object]
) -> None:
    """Raise if any mock index or phase is in both the reference and calibration sets.

    The prereg requires that no calibration mock enters the reference and,
    for the fallback, that no phase is in both sets.
    """
    reference = set(reference_ids)
    calibration = set(calibration_ids)
    if not reference or not calibration:
        raise ValueError("reference and calibration sets must both be non-empty")
    overlap = reference & calibration
    if overlap:
        raise ValueError(
            f"reference and calibration sets overlap: {sorted(map(str, overlap))}"
        )


def standardization_constants(
    reference_mock_galaxies: Sequence[Sequence[float]],
) -> StandardizationConstants:
    """Return per-feature mean and standard deviation from reference-mock galaxies.

    Pass the galaxies of the reference mocks (1-5,000) only, pooled, one row
    per galaxy in Q_S_FEATURES order. The prereg says "standardized with
    constants taken from the reference mocks only"; it does not name the
    constants, so this uses mean and sample standard deviation (ddof = 1).
    """
    rows = _feature_rows(reference_mock_galaxies, "reference_mock_galaxies")
    if len(rows) < 2:
        raise ValueError("at least two reference galaxies are required")
    means = []
    scales = []
    for column in zip(*rows):
        mean = math.fsum(column) / len(column)
        scale = math.sqrt(_sample_variance(column, mean))
        if scale <= 0.0:
            raise ValueError("a feature has zero spread in the reference mocks")
        means.append(mean)
        scales.append(scale)
    return StandardizationConstants(tuple(means), tuple(scales))


def standardize(
    galaxies: Sequence[Sequence[float]], constants: StandardizationConstants
) -> tuple[tuple[float, ...], ...]:
    """Apply the reference-mock constants identically to survey or mock galaxies."""
    rows = _feature_rows(galaxies, "galaxies")
    return tuple(
        tuple(
            (value - mean) / scale
            for value, mean, scale in zip(row, constants.means, constants.scales)
        )
        for row in rows
    )


def covariance_trace(standardized_galaxies: Sequence[Sequence[float]]) -> float:
    """Return tr Sigma-hat, the sum of the sample variances (ddof = 1) of the features."""
    rows = _feature_rows(standardized_galaxies, "standardized_galaxies")
    if len(rows) < 2:
        raise ValueError("at least two galaxies are required")
    return math.fsum(
        _sample_variance(column, math.fsum(column) / len(column))
        for column in zip(*rows)
    )


def reference_covariance_trace(
    standardized_reference_mocks: Sequence[Sequence[Sequence[float]]],
) -> float:
    """Return tr Sigma-hat_mock, fixed once from the reference mocks.

    Each item is one reference mock's standardized galaxies. The prereg says
    the reference set "fix[es] Sigma_mock once" but does not say whether
    Sigma_mock is pooled over all reference galaxies or averaged over mocks;
    this averages the per-mock traces (the trace of the mean per-mock
    covariance), so differences between mock means do not add to it.
    """
    if not standardized_reference_mocks:
        raise ValueError("at least one reference mock is required")
    traces = [covariance_trace(mock) for mock in standardized_reference_mocks]
    return math.fsum(traces) / len(traces)


def secretion_covariance_ratio(
    reference_trace: float, standardized_galaxies: Sequence[Sequence[float]]
) -> float:
    """Return Q_s = tr Sigma-hat_mock / tr Sigma-hat_obs.

    Used for the survey and for every calibration mock, each against the same
    reference_trace. tr Sigma-hat_obs = 0 is Not evaluable under the prereg's
    sparse-data limits, so it raises.
    """
    if not math.isfinite(reference_trace) or reference_trace <= 0:
        raise ValueError("reference_trace must be finite and positive")
    observed_trace = covariance_trace(standardized_galaxies)
    if observed_trace <= 0.0:
        raise ValueError("tr Sigma_obs = 0: Q_s is Not evaluable")
    return reference_trace / observed_trace


def q_s_sample_class(galaxy_count: int) -> str:
    """Classify a Q_s subsample under the prereg's sparse-data limits.

    1,000 or more: "confirmatory"; 200 to 999: "exploratory"; fewer than
    200: "not evaluable".
    """
    if isinstance(galaxy_count, bool) or not isinstance(galaxy_count, int):
        raise TypeError("galaxy_count must be an integer")
    if galaxy_count < 0:
        raise ValueError("galaxy_count must be non-negative")
    if galaxy_count >= 1000:
        return "confirmatory"
    if galaxy_count >= 200:
        return "exploratory"
    return "not evaluable"


def _sample_variance(values: Sequence[float], mean: float) -> float:
    return math.fsum((value - mean) ** 2 for value in values) / (len(values) - 1)


def _feature_rows(
    galaxies: Sequence[Sequence[float]], name: str
) -> tuple[tuple[float, ...], ...]:
    try:
        rows = tuple(tuple(float(value) for value in row) for row in galaxies)
    except (TypeError, ValueError) as error:
        raise TypeError(f"{name} must be rows of numbers") from error
    if not rows:
        raise ValueError(f"{name} must not be empty")
    width = len(Q_S_FEATURES)
    if any(len(row) != width for row in rows):
        raise ValueError(f"each row of {name} must have {width} features {Q_S_FEATURES}")
    if not all(math.isfinite(value) for row in rows for value in row):
        raise ValueError(f"{name} must contain only finite values")
    return rows


def _finite_values(values: Sequence[float], name: str) -> tuple[float, ...]:
    try:
        result = tuple(float(value) for value in values)
    except (TypeError, ValueError) as error:
        raise TypeError(f"{name} must be a sequence of numbers") from error
    if not result:
        raise ValueError(f"{name} must not be empty")
    if not all(math.isfinite(value) for value in result):
        raise ValueError(f"{name} must contain only finite values")
    return result


def _correlation_matrix(
    matrix: Sequence[Sequence[float]], name: str
) -> tuple[tuple[float, ...], ...]:
    try:
        rows = tuple(tuple(float(value) for value in row) for row in matrix)
    except (TypeError, ValueError) as error:
        raise TypeError(f"{name} must be a square numeric matrix") from error
    size = len(rows)
    if size == 0 or any(len(row) != size for row in rows):
        raise ValueError(f"{name} must be a non-empty square matrix")
    if any(not math.isfinite(value) for row in rows for value in row):
        raise ValueError(f"{name} must contain only finite values")
    tolerance = 1e-10
    for row in range(size):
        if not math.isclose(rows[row][row], 1.0, abs_tol=tolerance):
            raise ValueError(f"{name} must have a unit diagonal")
        for column in range(row + 1, size):
            if not math.isclose(
                rows[row][column], rows[column][row], abs_tol=tolerance
            ):
                raise ValueError(f"{name} must be symmetric")
    if any(abs(value) > 1.0 + tolerance for row in rows for value in row):
        raise ValueError(f"{name} entries must lie between -1 and 1")
    return rows

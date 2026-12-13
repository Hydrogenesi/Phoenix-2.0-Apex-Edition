"""Small, deterministic statistical primitives for preregistered tests.

These functions do not implement catalog selection, measurement, mock
generation, or the boundary-profile fitting procedure.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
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
    """Return the squared off-diagonal Frobenius distance between matrices."""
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
    """Derive a stable 64-bit seed for a named random stream."""
    if isinstance(master_seed, bool) or not isinstance(master_seed, int):
        raise TypeError("master_seed must be an integer")
    if master_seed < 0:
        raise ValueError("master_seed must be non-negative")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("label must be a non-empty string")
    payload = f"{master_seed}:{label}".encode("utf-8")
    digest = hashlib.blake2b(payload, digest_size=8).digest()
    return int.from_bytes(digest, byteorder="big", signed=False)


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

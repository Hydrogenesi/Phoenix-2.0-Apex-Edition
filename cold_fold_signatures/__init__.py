"""Statistical primitives for the Cold Fold signature preregistration."""

from .statistics import (
    Alternative,
    boundary_statistic,
    correlation_discrepancy,
    derive_seed,
    empirical_p_value,
    handedness_statistic,
    holm_bonferroni,
)

__all__ = [
    "Alternative",
    "boundary_statistic",
    "correlation_discrepancy",
    "derive_seed",
    "empirical_p_value",
    "handedness_statistic",
    "holm_bonferroni",
]

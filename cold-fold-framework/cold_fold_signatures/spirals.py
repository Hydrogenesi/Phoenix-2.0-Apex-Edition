"""Select spirals for Q_s in the survey and in the mocks (prereg amendment A15).

Both sides use the same Galaxy Zoo vote cutoffs. A mock galaxy is kept if its own
IllustrisTNG counterpart is a spiral. Where the mocks have a larger share of
spirals than the survey at the same brightness and redshift, the excess is
removed at random. Spirals are never added.

The survey side uses counts, magnitudes, redshifts and vote fractions only.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from .features import MAX_REDSHIFT, MIN_REDSHIFT
from .mock_masses import MASTER_SEED
from .statistics import (
    FALLBACK_REFERENCE_PHASES,
    REFERENCE_MOCK_INDICES,
    derive_seed,
)

# Willett et al. 2013, Table 3.
MIN_FEATURED, MIN_NOT_EDGE_ON, MIN_SPIRAL_ARMS = 0.430, 0.715, 0.619

CHECK_GALAXIES, MAX_MEDIAN_DIFFERENCE = 1000, 0.05

MAGNITUDE_EDGES = np.linspace(-27, -12, 61)  # absolute r, 0.25 mag wide
REDSHIFT_EDGES = np.linspace(MIN_REDSHIFT, MAX_REDSHIFT, 5)


def is_spiral(featured, not_edge_on, spiral_arms) -> np.ndarray:
    """Apply the cutoffs to vote fractions. A missing fraction is not a spiral."""
    return (
        (np.asarray(featured) >= MIN_FEATURED)
        & (np.asarray(not_edge_on) >= MIN_NOT_EDGE_ON)
        & (np.asarray(spiral_arms) >= MIN_SPIRAL_ARMS)
    )


def model_reproduces_catalogue(model, catalogue, redshift) -> bool:
    """Say if the Galaxy Zoo DESI model may be used on the mocks.

    model and catalogue hold the three vote fractions of the same galaxies, one
    row each. The galaxies must lie outside the survey's redshift range. If this
    is False, Q_s is Not evaluable.
    """
    model, catalogue, z = (np.asarray(x, float) for x in (model, catalogue, redshift))
    if not model.shape == catalogue.shape == (CHECK_GALAXIES, 3) or z.shape != (
        CHECK_GALAXIES,
    ):
        raise ValueError(f"need three fractions for exactly {CHECK_GALAXIES} galaxies")
    if not all(np.isfinite(x).all() for x in (model, catalogue, z)):
        raise ValueError("fractions and redshifts must be finite")
    if ((z >= MIN_REDSHIFT) & (z < MAX_REDSHIFT)).any():
        raise ValueError("the galaxies must lie outside the survey's redshift range")
    difference = np.median(abs(model - catalogue), axis=0)
    # The tolerance keeps rounding from failing a difference of exactly 0.05.
    return bool((difference <= MAX_MEDIAN_DIFFERENCE + 1e-12).all())


def count_spirals(absolute_r, redshift, spiral) -> np.ndarray:
    """Count all galaxies and spirals in bins of brightness and redshift.

    Give every galaxy that passes the magnitude limit, not only the spirals.
    """
    magnitude, z = np.asarray(absolute_r, float), np.asarray(redshift, float)
    spiral = np.asarray(spiral, dtype=bool)
    _bins(magnitude, z)
    edges = (MAGNITUDE_EDGES, REDSHIFT_EDGES)
    return np.stack([
        np.histogram2d(magnitude[chosen], z[chosen], edges)[0]
        for chosen in (np.ones(len(z), dtype=bool), spiral)
    ])  # fmt: skip


@dataclass(frozen=True)
class ExcessRemoval:
    """The chance of keeping a mock spiral, by brightness and redshift bin."""

    probability: np.ndarray
    shortfall: np.ndarray  # survey share minus mock share, where the mocks have less
    unchecked: int  # mock galaxies in bins without any survey galaxy

    def keep(self, absolute_r, redshift, spiral, mock: int | str) -> np.ndarray:
        """Return which galaxies of one mock enter Q_s."""
        bins = _bins(np.asarray(absolute_r, float), np.asarray(redshift, float))
        seed = derive_seed(MASTER_SEED, f"spiral-excess/{mock}")
        numbers = np.random.default_rng(seed).random(len(bins[0]))
        return np.asarray(spiral, dtype=bool) & (numbers < self.probability[bins])


def fit_excess_removal(
    survey: np.ndarray, mocks: Mapping[int | str, np.ndarray]
) -> ExcessRemoval:
    """Compare count_spirals of the survey with those of the reference mocks.

    The mocks are pooled, so that real differences between mocks stay.
    """
    if not mocks or not all(_is_reference(key) for key in mocks):
        raise ValueError("only reference mocks may set the removal")
    total, spirals = np.sum(list(mocks.values()), axis=0)
    both = (survey[0] > 0) & (total > 0)
    survey_share, mock_share = (
        np.divide(some, every, out=np.zeros_like(every), where=both)
        for every, some in (survey, (total, spirals))
    )
    excess = both & (mock_share > survey_share)
    probability = np.ones_like(total)
    probability[excess] = survey_share[excess] / mock_share[excess]
    shortfall = np.clip(survey_share - mock_share, 0, None)
    return ExcessRemoval(probability, shortfall, int(total[survey[0] == 0].sum()))


def _is_reference(key):
    if isinstance(key, str):
        return key.split("/")[0] in FALLBACK_REFERENCE_PHASES
    return key in REFERENCE_MOCK_INDICES


def _bins(magnitude, z):
    if not ((z >= MIN_REDSHIFT) & (z < MAX_REDSHIFT)).all():
        raise ValueError("a redshift is outside the survey's range")
    if not (
        (magnitude >= MAGNITUDE_EDGES[0]) & (magnitude < MAGNITUDE_EDGES[-1])
    ).all():
        raise ValueError("an absolute magnitude is missing or outside -27 to -12")
    return tuple(
        np.searchsorted(edges, x, side="right") - 1
        for edges, x in ((MAGNITUDE_EDGES, magnitude), (REDSHIFT_EDGES, z))
    )

"""Put the fast mocks' halo masses on the AbacusSummit scale (prereg amendment A14).

Friends-of-friends masses are mapped to AbacusSummit L1 masses by matching the
number of halos per volume above each mass. One map serves every mock, so that
the real differences between mocks stay. L1 masses are used as virial masses.

V6 is judged on the masses before the map, as registered.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from .statistics import (
    CALIBRATION_MOCK_INDICES,
    FALLBACK_CALIBRATION_PHASES,
    FALLBACK_REFERENCE_PHASES,
)

FAST_VOLUME, BASE_VOLUME = 640.0**3, 2000.0**3  # one box, (Mpc/h)^3
Q_S_HALO_LIMIT = 11.5  # log10 solar masses: V6 must pass from here up
MASS_EDGES = np.linspace(10, 17, 1401)  # log10 solar masses
MIN_HALOS = 10  # rarer halos take the mass shift of the last well-sampled mass


def count_halos(log_masses) -> np.ndarray:
    """Count one box's halos in fine mass bins, so its halos need not be kept."""
    masses = np.asarray(log_masses, dtype=float)
    if not ((masses >= MASS_EDGES[0]) & (masses <= MASS_EDGES[-1])).all():
        raise ValueError("log10 halo masses must lie between 10 and 17")
    return np.histogram(masses, MASS_EDGES)[0]


@dataclass(frozen=True)
class HaloMassMap:
    """Matching log10 masses: friends-of-friends and AbacusSummit L1."""

    friends: np.ndarray
    l1: np.ndarray

    def __call__(self, log_mass):
        """Return L1 masses. NaN below the smallest mass that could be matched."""
        x = np.asarray(log_mass, dtype=float)
        inside = np.interp(x, self.friends, self.l1, left=np.nan)
        above = x + self.l1[-1] - self.friends[-1]
        return np.where(x > self.friends[-1], above, inside)


def fit_halo_mass_map(
    fast: Mapping[int, np.ndarray],
    base: Mapping[str, np.ndarray],
    fast_volume: float = FAST_VOLUME,
    base_volume: float = BASE_VOLUME,
) -> HaloMassMap:
    """Fit the map from count_halos of calibration mocks and of ph000 to ph019."""
    phases = {*FALLBACK_REFERENCE_PHASES, *FALLBACK_CALIBRATION_PHASES}
    wrong = [k for k in fast if k not in CALIBRATION_MOCK_INDICES]
    wrong += [k for k in base if k not in phases]
    if wrong or not fast or not base:
        raise ValueError(f"these may not be used to fit the map: {wrong or 'no boxes'}")
    fast_above, base_above = (
        np.append(np.sum(list(boxes.values()), axis=0)[::-1].cumsum()[::-1], 0)
        for boxes in (fast, base)
    )
    fast_density = fast_above / (len(fast) * fast_volume)
    base_density = base_above / (len(base) * base_volume)
    # Keep masses with enough halos in both, and leave out the flat part of the
    # curve below the smallest halo, where the density says nothing about mass.
    fast_ok = (fast_above >= MIN_HALOS) & (fast_above < fast_above[0])
    base_ok = (base_above >= MIN_HALOS) & (base_above < base_above[0])
    if not fast_ok.any() or not base_ok.any():
        raise ValueError("too few halos to fit the map")
    known = np.log(base_density[base_ok])[::-1]  # np.interp needs increasing x
    wanted = np.log(fast_density[fast_ok])
    l1 = np.interp(wanted, known, MASS_EDGES[base_ok][::-1], left=np.nan, right=np.nan)
    found = np.isfinite(l1)
    if not found.any():
        raise ValueError("the two sets of halos have no density in common")
    return HaloMassMap(MASS_EDGES[fast_ok][found], l1[found])


def v6_allows_fast_mocks(passed: Mapping[tuple[float, float], bool]) -> bool:
    """Say if Q_s may use the fast mocks, given V6's outcome in each mass bin.

    Keys are the bins' lower and upper log10 mass. Bins that miss part of the
    range from Q_S_HALO_LIMIT up to the last bin do not count as a pass.
    """
    reached = Q_S_HALO_LIMIT
    for low, high in sorted(passed):
        if high <= Q_S_HALO_LIMIT:
            continue
        if low > reached or not passed[low, high]:
            return False
        reached = max(reached, high)
    return reached > Q_S_HALO_LIMIT

"""Give mock galaxies an IllustrisTNG counterpart and an r magnitude (amendment A14).

The counterpart is drawn at random from the TNG100-1 galaxies close in stellar
mass and in the galaxy's own peak halo mass. Its rest-frame magnitude with dust
(Nelson et al. 2018, Model C) is shifted by the difference in stellar mass and
moved to the mock galaxy's redshift. Nothing is tuned to make V8 pass.

The small difference between the SDSS and Legacy Surveys r filters is ignored.
Milky Way dust is not added here: survey and mocks must use the same convention.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import numpy as np
from scipy.spatial import cKDTree

from .features import COSMOLOGY
from .mock_masses import MASTER_SEED
from .statistics import derive_seed

MAGNITUDE_LIMIT = 19.0  # Galaxy Zoo DESI: r < 19.0
MATCH_WIDTHS = np.array([0.1, 0.2])  # dex: stellar mass, peak halo mass
MIN_MATCHES = 10

# Chilingarian et al. 2010, Tables A2 and A3: SDSS g and r K-corrections. Rows
# are powers of z, columns powers of the observed g - r.
K_G = np.array([
    [0, 0, 0, 0],
    [-0.900332, 3.97338, 0.774394, -1.09389],
    [3.65877, -8.04213, 11.0321, 0.781176],
    [-16.7457, -31.1241, -17.5553, 0],
    [87.3565, 71.5801, 0, 0],
    [-123.671, 0, 0, 0],
])  # fmt: skip
K_R = np.array([
    [0, 0, 0, 0],
    [-1.61294, 3.81378, -3.56114, 2.47133],
    [9.13285, 9.85141, -5.1432, -7.02213],
    [-81.8341, -30.3631, 38.5052, 0],
    [250.732, -25.0159, 0, 0],
    [-215.377, 0, 0, 0],
])  # fmt: skip


def k_corrections(z, observed_colour):
    """Return the g and r K-corrections for an observed g - r."""
    z, colour = np.broadcast_arrays(np.asarray(z, float), observed_colour)
    return tuple(np.polynomial.polynomial.polyval2d(z, colour, k) for k in (K_G, K_R))


def apparent_r(absolute_g, absolute_r, z):
    """Return apparent r magnitudes from rest-frame absolute g and r."""
    z = np.asarray(z, dtype=float)
    rest = np.asarray(absolute_g, float) - absolute_r
    colour = rest
    for _ in range(30):  # the correction needs the observed colour it produces
        k_g, k_r = k_corrections(z, colour)
        colour = rest + k_g - k_r
    return absolute_r + COSMOLOGY.distmod(z).value + k_r


def absolute_r(apparent_g, apparent_r, z):
    """Return rest-frame absolute r magnitudes from apparent g and r."""
    k_r = k_corrections(z, np.asarray(apparent_g, float) - apparent_r)[1]
    return apparent_r - COSMOLOGY.distmod(z).value - k_r


def nanomaggies(magnitude):
    """Return the flux to inject for an apparent magnitude."""
    return 10 ** ((22.5 - np.asarray(magnitude, float)) / 2.5)


def match_numbers(mock: int | str, count: int) -> np.ndarray:
    """Return one mock's uniform random numbers for matching its central galaxies."""
    return np.random.default_rng(derive_seed(MASTER_SEED, f"tng-match/{mock}")).random(
        count
    )


@dataclass(frozen=True)
class TngGalaxies:
    """TNG100-1 galaxies: log10 solar masses, and absolute magnitudes with dust."""

    log_stellar_mass: np.ndarray
    log_peak_mass: np.ndarray
    absolute_g: np.ndarray
    absolute_r: np.ndarray

    def __post_init__(self):
        columns = [
            self.log_stellar_mass,
            self.log_peak_mass,
            self.absolute_g,
            self.absolute_r,
        ]
        if len({np.shape(c) for c in columns}) > 1 or np.ndim(columns[0]) != 1:
            raise ValueError(
                "the four columns must be one-dimensional and equally long"
            )
        if len(columns[0]) < MIN_MATCHES:
            raise ValueError(f"need at least {MIN_MATCHES} galaxies")
        if not np.isfinite(columns).all():
            raise ValueError("masses and magnitudes must be finite")

    @cached_property
    def _tree(self):
        return cKDTree(self._scaled(self.log_stellar_mass, self.log_peak_mass))

    @staticmethod
    def _scaled(log_stellar_mass, log_peak_mass):
        return np.column_stack([log_stellar_mass, log_peak_mass]) / MATCH_WIDTHS

    def match(self, log_stellar_mass, log_peak_mass, numbers) -> np.ndarray:
        """Return the index of each mock galaxy's counterpart.

        numbers are uniform random numbers from 0 to 1, one for each galaxy.
        """
        points = self._scaled(log_stellar_mass, log_peak_mass)
        if not len(points):
            return np.empty(0, dtype=int)
        near = self._tree.query_ball_point(points, 1, p=np.inf, return_sorted=True)
        few = np.flatnonzero([len(found) < MIN_MATCHES for found in near])
        if len(few):
            nearest = self._tree.query(points[few], MIN_MATCHES)[1]
            for i, found in zip(few, nearest, strict=True):
                near[i] = found
        return np.array(
            [found[int(u * len(found))] for found, u in zip(near, numbers, strict=True)]
        )

    def r_magnitude(self, index, log_stellar_mass, z):
        """Return apparent r of mock galaxies that have these counterparts."""
        shift = -2.5 * (np.asarray(log_stellar_mass) - self.log_stellar_mass[index])
        return apparent_r(
            self.absolute_g[index] + shift, self.absolute_r[index] + shift, z
        )

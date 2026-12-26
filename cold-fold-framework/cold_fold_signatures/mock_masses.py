"""Give mock galaxies halo masses and stellar masses (prereg amendments A12 and A13).

A mock galaxy's log stellar mass is the A11 median relation at its true halo
mass, plus a seeded Gaussian offset. Three scatter models are registered: main,
which gives the registered test; low, which a positive result must also pass;
and high, which is reported only.

The relation uses each galaxy's own peak halo mass. For a central that is the
virial mass of its host halo. For a satellite it is drawn from a published
subhalo mass function, and never set to the host's mass, which would fake a
Q_s signal. The caller must supply virial masses: see mock_halos.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

import numpy as np

from .features import HALO_MASS_RANGE, stellar_mass
from .statistics import derive_seed

MASTER_SEED = 20261203
SCATTER_MODELS = ("main", "low", "high")

# Behroozi et al. 2019, scatter in stellar mass at fixed peak halo mass, z = 0,
# all galaxies. Read from the figure's vector data.
_LOG_HALO = (10.5, 11.1, 11.5, 11.9, 12.3, 12.9, 13.5, 14.1, 14.5)
_INTRINSIC = (0.33, 0.30, 0.29, 0.26, 0.23, 0.22, 0.21, 0.21, 0.17)
_HIGH_MASS_ERROR = 0.16  # Zou et al. 2024, DESI against COSMOS

# Shao et al. 2026, DESI DR1 centrals: dex, with halo masses in solar masses.
_LOW_FLOOR, _LOW_PIVOT = 0.17, 12.20
_LOW_SLOPE = (0.68 - 0.17) / (12.20 - 10.67)


# Rodriguez-Puebla et al. 2016: number of subhalos with peak mass above mu times
# the host's virial mass, up to a constant, on a grid of log10 mu from -6 to 0.
_LOG_MU = np.linspace(-6, 0, 6001)
_LOG_NUMBER = -0.749 * (_LOG_MU - np.log10(0.042)) - (
    10**_LOG_MU / 0.199
) ** 1.088 / np.log(10)
MAX_DRAWS = 1000


def mass_scatter(log_halo_mass, z, model: str = "main"):
    """Return the total scatter in dex of log stellar mass at a halo mass."""
    halo = np.asarray(log_halo_mass, dtype=float)
    if model == "low":
        return _LOW_FLOOR + _LOW_SLOPE * np.maximum(_LOW_PIVOT - halo, 0)
    if model == "main":
        error = 0.070 + 0.071 * np.asarray(z, dtype=float)
    elif model == "high":
        error = _HIGH_MASS_ERROR
    else:
        raise ValueError(f"{model!r} is not one of {SCATTER_MODELS}")
    return np.hypot(np.interp(halo, _LOG_HALO, _INTRINSIC), error)


def mass_offsets(mock: int | str, count: int) -> np.ndarray:
    """Return one mock's standard normal offsets, the same for every model."""
    seed = derive_seed(MASTER_SEED, f"stellar-mass-scatter/{mock}")
    return np.random.default_rng(seed).standard_normal(count)


def mock_stellar_mass(log_halo_mass, z, offsets, model: str = "main"):
    """Return log10 stellar masses of mock galaxies from their true halo masses."""
    if np.shape(offsets) != np.shape(log_halo_mass):
        raise ValueError("need one offset per galaxy")
    scatter = mass_scatter(log_halo_mass, z, model)
    return stellar_mass(log_halo_mass, z) + scatter * offsets


def subhalo_peak_mass(log_host_mass, uniform):
    """Return log10 peak masses of satellites from uniform random numbers.

    0 gives the host's mass and 1 gives the lower limit of the fitted range.
    """
    host = np.asarray(log_host_mass, dtype=float)
    most = 10 ** np.interp(HALO_MASS_RANGE[0] - host, _LOG_MU, _LOG_NUMBER)
    least = 10 ** _LOG_NUMBER[-1]
    number = least + np.asarray(uniform) * (most - least)
    # np.interp needs increasing x, so both arrays are reversed.
    return host + np.interp(np.log10(number), _LOG_NUMBER[::-1], _LOG_MU[::-1])


@dataclass(frozen=True)
class Satellites:
    """Masses in the order of the hosts given. NaN where no draw passed."""

    log_peak_mass: np.ndarray
    log_stellar_mass: np.ndarray
    match_number: np.ndarray  # uniform, picks the IllustrisTNG counterpart

    @property
    def kept(self) -> np.ndarray:
        return np.isfinite(self.log_stellar_mass)

    @property
    def dropped(self) -> int:
        return int(np.count_nonzero(~self.kept))


def draw_satellites(
    log_host_mass,
    z,
    passes: Callable[[np.ndarray, np.ndarray, np.ndarray, np.ndarray], np.ndarray],
    mock: int | str,
    model: str = "main",
) -> Satellites:
    """Draw a peak mass and a stellar mass for each satellite.

    log_host_mass has one entry per satellite, so a host appears once for each.
    passes(log_stellar_mass, z, log_peak_mass, match_number) says which galaxies
    the sample selection keeps; the others are drawn again, up to MAX_DRAWS times.
    """
    host, z = np.broadcast_arrays(np.asarray(log_host_mass, float), z)
    if host.ndim != 1:
        raise ValueError("host masses must be a one-dimensional array")
    rng = np.random.default_rng(derive_seed(MASTER_SEED, f"satellites/{mock}"))
    peak, mass, number = (np.full(host.shape, np.nan) for _ in range(3))
    waiting = np.flatnonzero(host > HALO_MASS_RANGE[0])
    for _ in range(MAX_DRAWS):
        if not len(waiting):
            break
        # Draw for every satellite each time, so that one satellite's numbers do
        # not depend on the others or on the scatter model.
        uniform, offsets = rng.random(len(host)), rng.standard_normal(len(host))
        new_number = rng.random(len(host))[waiting]
        new_peak = subhalo_peak_mass(host[waiting], uniform[waiting])
        new_mass = mock_stellar_mass(new_peak, z[waiting], offsets[waiting], model)
        passed = np.asarray(
            passes(new_mass, z[waiting], new_peak, new_number), dtype=bool
        )
        peak[waiting[passed]] = new_peak[passed]
        mass[waiting[passed]] = new_mass[passed]
        number[waiting[passed]] = new_number[passed]
        waiting = waiting[~passed]
    return Satellites(peak, mass, number)


def q_s_claim(passed: Mapping[str, bool]) -> bool:
    """Say if a positive Q_s result may be claimed, given each model's test outcome."""
    missing = [model for model in SCATTER_MODELS if model not in passed]
    if missing:
        raise ValueError(f"all three results are required; missing {missing}")
    return bool(passed["main"] and passed["low"])

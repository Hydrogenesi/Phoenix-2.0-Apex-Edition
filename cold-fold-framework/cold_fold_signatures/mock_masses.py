"""Give mock galaxies stellar masses with halo mass scatter (prereg amendment A12).

A mock galaxy's log stellar mass is the A11 median relation at its true halo
mass, plus a seeded Gaussian offset. Three scatter models are registered: main,
which gives the registered test; low, which a positive result must also pass;
and high, which is reported only.

The relation uses each galaxy's own peak halo mass. How a satellite gets one in
the fast mocks is still open, so the caller must supply it.
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from .features import stellar_mass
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


def q_s_claim(passed: Mapping[str, bool]) -> bool:
    """Say if a positive Q_s result may be claimed, given each model's test outcome."""
    missing = [model for model in SCATTER_MODELS if model not in passed]
    if missing:
        raise ValueError(f"all three results are required; missing {missing}")
    return bool(passed["main"] and passed["low"])

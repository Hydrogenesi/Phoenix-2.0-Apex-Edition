"""Build the four Q_s features and compute Q_s over mocks.

Prereg, Variables and amendments A1, A8, A10 and A11. The survey and the mocks go
through the same functions:

- log M: log10 of the stellar mass in solar masses (survey: DESI DR1 MASS_CG).
- lambda_spin = R_e / R_vir. R_e comes from the shape pipeline and is converted
  to kpc at the redshift. R_vir comes from log M through the inverted
  UniverseMachine stellar-to-halo mass relation (Behroozi et al. 2019).
- e and c: from the shape pipeline.

Only galaxies with log M of at least 10 are used (amendment A14).

q_s_over_mocks accepts mocks only, so that it cannot unblind the survey.

Amendment A11 (approved 25 Dec 2026) fixes which of the paper's fits is used,
the virial overdensity behind R_vir, and the cosmology for distances.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
from astropy.cosmology import FlatLambdaCDM

from .shapes import ShapeResult, ShapeStatus
from .statistics import (
    CALIBRATION_MOCK_INDICES,
    FALLBACK_CALIBRATION_PHASES,
    FALLBACK_REFERENCE_PHASES,
    Q_S_FEATURES,
    REFERENCE_MOCK_INDICES,
    StandardizationConstants,
)

# AbacusSummit c000 (Planck 2018): h = 0.6736 and
# Omega_m = (0.02237 + 0.12 + 0.0006442) / h^2, neutrinos included.
COSMOLOGY = FlatLambdaCDM(H0=67.36, Om0=(0.02237 + 0.12 + 0.0006442) / 0.6736**2)

MIN_REDSHIFT, MAX_REDSHIFT = 0.02, 0.10  # prereg: 0.02 <= z < 0.10
MIN_LOG_STELLAR_MASS = 10.0  # amendment A14: missing small halos fake a lower Q_s
MIN_GALAXIES = 1000  # prereg: fewer leave Q_s not evaluable

# Behroozi et al. 2019, appendix J, first row of the table: observed stellar
# mass, all galaxies, centrals and satellites, intrahalo light excluded.
SMHM = {
    "eps": (-1.435, 1.831, 1.368, -0.217),
    "m1": (12.035, 4.556, 4.417, -0.731),
    "alpha": (1.963, -2.316, -1.732, 0.178),
    "beta": (0.482, -0.841, 0.0, -0.471),
    "log_gamma": (-1.034, -3.100, 0.0, -1.055),
}
SMHM_DELTA = 0.411
HALO_MASS_RANGE = (10.5, 15.0)  # log10 solar masses, where the fit was made


def stellar_mass(log_halo_mass, z):
    """Return the median log10 stellar mass at a log10 peak halo mass (solar masses)."""
    z = np.asarray(z, dtype=float)
    a = 1 / (1 + z)
    eps, m1, alpha, beta, log_gamma = (
        p0 + pa * (a - 1) - plna * np.log(a) + pz * z
        for p0, pa, plna, pz in SMHM.values()
    )
    x = log_halo_mass - m1
    bump = 10**log_gamma * np.exp(-0.5 * (x / SMHM_DELTA) ** 2)
    return m1 + eps - np.log10(10 ** (-alpha * x) + 10 ** (-beta * x)) + bump


def halo_mass(log_stellar_mass, z):
    """Invert stellar_mass by bisection. NaN outside the fitted halo mass range."""
    target, z = np.broadcast_arrays(np.asarray(log_stellar_mass, float), z)
    low, high = (np.full(target.shape, limit) for limit in HALO_MASS_RANGE)
    valid = (target >= stellar_mass(low, z)) & (target <= stellar_mass(high, z))
    for _ in range(50):
        middle = (low + high) / 2
        below = stellar_mass(middle, z) < target
        low, high = np.where(below, middle, low), np.where(below, high, middle)
    return np.where(valid, (low + high) / 2, np.nan)


def virial_radius_kpc(log_halo_mass, z):
    """Return the virial radius in physical kpc, with the overdensity of Bryan & Norman 1998.

    This is the halo mass definition behind the stellar-to-halo mass relation.
    """
    x = COSMOLOGY.Om(z) - 1
    contrast = 18 * np.pi**2 + 82 * x - 39 * x**2
    density = contrast * COSMOLOGY.critical_density(z).to_value("Msun / kpc3")
    return np.cbrt(3 * 10 ** np.asarray(log_halo_mass, float) / (4 * np.pi * density))


def angular_size_kpc(arcsec, z):
    """Return the physical size in kpc of an angle at a redshift."""
    distance = COSMOLOGY.angular_diameter_distance(z).to_value("kpc")
    return np.radians(np.asarray(arcsec, float) / 3600) * distance


@dataclass(frozen=True)
class Sample:
    """Feature rows in Q_S_FEATURES order, and why other galaxies were left out."""

    features: np.ndarray
    excluded: dict[str, int]


def q_s_feature_sample(
    shapes: Sequence[ShapeResult],
    log_stellar_mass: Sequence[float],
    redshift: Sequence[float],
) -> Sample:
    """Return the Q_s features of the galaxies that have all four.

    Each excluded galaxy is counted once, under the first reason that applies:
    its shape status, redshift, no_mass, below_mass_floor, then mass_out_of_range.
    """
    mass = np.asarray(log_stellar_mass, dtype=float)
    z = np.asarray(redshift, dtype=float)
    if not mass.shape == z.shape == (len(shapes),):
        raise ValueError("shapes, masses and redshifts must have the same length")
    reasons = np.array(
        ["" if s.status is ShapeStatus.OK else s.status.value for s in shapes],
        dtype=object,
    )
    reasons[(reasons == "") & ~((z >= MIN_REDSHIFT) & (z < MAX_REDSHIFT))] = "redshift"
    reasons[(reasons == "") & ~np.isfinite(mass)] = "no_mass"
    reasons[(reasons == "") & (mass < MIN_LOG_STELLAR_MASS)] = "below_mass_floor"
    usable = reasons == ""
    halo = np.full(mass.shape, np.nan)
    halo[usable] = halo_mass(mass[usable], z[usable])
    reasons[usable & np.isnan(halo)] = "mass_out_of_range"

    kept = np.flatnonzero(reasons == "")
    e, r_e, c = (
        np.array([getattr(shapes[i], name) for i in kept], dtype=float)
        for name in ("e", "r_e_arcsec", "c")
    )
    z, mass, halo = z[kept], mass[kept], halo[kept]
    if len(kept):
        spin = angular_size_kpc(r_e, z) / virial_radius_kpc(halo, z)
    else:
        spin = np.empty(0)
    excluded = Counter(reason for reason in reasons if reason)
    return Sample(np.column_stack([mass, spin, e, c]), dict(excluded))


@dataclass(frozen=True)
class SampleSummary:
    """All that Q_s needs from one sample, so that its galaxies need not be kept."""

    count: int
    means: np.ndarray
    covariance: np.ndarray  # unstandardized, ddof = 1


def summarize(features: np.ndarray) -> SampleSummary:
    """Summarise one mock's feature rows."""
    rows = np.asarray(features, dtype=float)
    if rows.ndim != 2 or rows.shape[1] != len(Q_S_FEATURES) or len(rows) < 2:
        raise ValueError(f"need at least two rows of {Q_S_FEATURES}")
    if not np.isfinite(rows).all():
        raise ValueError("features must be finite")
    return SampleSummary(len(rows), rows.mean(axis=0), np.cov(rows, rowvar=False))


@dataclass(frozen=True)
class QsReference:
    """The fixed mock side of Q_s, from the reference mocks only."""

    constants: StandardizationConstants
    trace: float  # tr Sigma_mock, the mean of the reference mocks' traces

    def standardized_trace(self, sample: SampleSummary) -> float:
        scales = np.array(self.constants.scales)
        return math.fsum(np.diag(sample.covariance) / scales**2)

    def q_s(self, sample: SampleSummary) -> float:
        """Return tr Sigma_mock / tr Sigma for one sample."""
        trace = self.standardized_trace(sample)
        if trace <= 0:
            raise ValueError("tr Sigma_obs = 0: Q_s is Not evaluable")
        return self.trace / trace


@dataclass(frozen=True)
class MockQs:
    """Q_s of every calibration mock, which is the null distribution."""

    reference: QsReference
    q_s: dict[int | str, float]
    too_few: tuple[int | str, ...]  # mocks set aside for having too few galaxies


def q_s_over_mocks(
    summaries: Mapping[int | str, SampleSummary], min_galaxies: int = MIN_GALAXIES
) -> MockQs:
    """Compute Q_s for the calibration mocks against the reference mocks.

    Keys say which set a mock is in: the mock index 1 to 10,000, or, for the
    boxes-only fallback, the phase and cone as in "ph003/cone12". Any other
    key raises, including the held-out phases and the survey.
    """
    if len({isinstance(key, str) for key in summaries}) > 1:
        raise ValueError("fast mocks and fallback cones must not be mixed")
    ordered = sorted(summaries)
    in_reference = {key: _in_reference_set(key) for key in ordered}
    too_few = tuple(key for key in ordered if summaries[key].count < min_galaxies)
    kept = [key for key in ordered if key not in set(too_few)]
    reference = _reference([summaries[key] for key in kept if in_reference[key]])
    q_s = {key: reference.q_s(summaries[key]) for key in kept if not in_reference[key]}
    return MockQs(reference, q_s, too_few)


def _in_reference_set(key):
    if isinstance(key, str):
        phase = key.split("/")[0]
        if phase in FALLBACK_REFERENCE_PHASES:
            return True
        if phase in FALLBACK_CALIBRATION_PHASES:
            return False
    elif key in REFERENCE_MOCK_INDICES:
        return True
    elif key in CALIBRATION_MOCK_INDICES:
        return False
    raise ValueError(f"{key!r} is not a reference or calibration mock")


def _reference(mocks):
    """Pool the mocks for the standardization constants, and average their traces."""
    if not mocks:
        raise ValueError("at least one usable reference mock is required")
    counts = np.array([mock.count for mock in mocks], dtype=float)
    means = np.array([mock.means for mock in mocks])
    variances = np.array([np.diag(mock.covariance) for mock in mocks])
    total = counts.sum()
    centre = counts @ means / total
    squares = (counts - 1) @ variances + counts @ (means - centre) ** 2
    scales = np.sqrt(squares / (total - 1))
    if not (scales > 0).all():
        raise ValueError("a feature has zero spread in the reference mocks")
    constants = StandardizationConstants(tuple(centre.tolist()), tuple(scales.tolist()))
    traces = (variances / scales**2).sum(axis=1)
    return QsReference(constants, math.fsum(traces) / len(traces))

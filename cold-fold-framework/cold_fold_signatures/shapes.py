"""Raw-image galaxy shapes for Q_s: eccentricity e, half-light radius R_e, concentration c.

Implements prereg amendments A1 (18 Dec 2026) and A10 (25 Dec 2026). The same function measures
survey galaxies and mock galaxies injected into survey images:

- e = sqrt(1 - q^2), q from PSF-corrected adaptive moments (GalSim HSM,
  re-Gaussianization, Hirata & Seljak 2003).
- R_e = r50, the radius enclosing 50% of the light, after PSF correction.
- c = r90 / r50, after PSF correction.

The radii are corrected with a multi-Gaussian expansion (Emsellem et al. 1994;
Cappellari 2002): the light profiles of the galaxy and the PSF are written as
sums of circular Gaussians, for which blurring has an exact formula.
Correcting R_e and c extends A1 and follows amendment A10 (25 Dec 2026).

This module measures one postage stamp. It does not fetch images, choose
galaxies, inject mocks or compute Q_s. It needs requirements-shapes.txt.

The values in ShapeConfig are working settings, accepted by the author on
25 Dec 2026 for the mock tests and not yet frozen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

import galsim
import numpy as np
from scipy.optimize import nnls

# Each pixel is split into SUBPIXELS x SUBPIXELS equal parts at aperture edges.
SUBPIXELS = 5

# Widths of the Gaussians in a light profile are log-spaced by about this factor.
GAUSSIAN_STEP = 1.3


@dataclass(frozen=True)
class ShapeConfig:
    """Measurement settings, to be frozen before unblinding."""

    pixel_scale: float = 0.262  # arcsec per pixel, Legacy Surveys coadds
    min_resolution: float = 1 / 3  # HSM resolution factor, 0 = point source
    petrosian_ratio: float = 0.2
    petrosian_factor: float = 2.0  # total light = light inside this many r_P
    noise_realizations: int = 32  # remeasurements behind e_err (about 13% precision)


class ShapeStatus(Enum):
    """Why a galaxy was measured or excluded. Every exclusion is counted."""

    OK = "ok"
    MASKED = "masked"  # flagged or zero-weight pixel inside the aperture
    TRUNCATED = "truncated"  # aperture does not fit in the stamp
    NO_MOMENTS = "no_moments"  # adaptive moments did not converge
    UNRESOLVED = "unresolved"  # too small for a reliable PSF correction
    UNPHYSICAL = "unphysical"  # corrected distortion is 1 or more
    NO_PROFILE = "no_profile"  # the PSF-corrected light profile has no radii
    NO_PSF = "no_psf"  # too few usable stars near the galaxy


@dataclass(frozen=True)
class ShapeResult:
    """One galaxy. All measurements are None unless status is OK."""

    status: ShapeStatus
    e: float | None = None
    e_err: float | None = None
    q: float | None = None
    position_angle_deg: float | None = None  # counterclockwise from +x, [0, 180)
    r_e_arcsec: float | None = None
    c: float | None = None
    resolution: float | None = None
    snr: float | None = None  # light over noise inside the aperture, as observed


def measure_shape(
    image: np.ndarray,
    invvar: np.ndarray,
    mask: np.ndarray,
    psf: np.ndarray,
    noise_seed: int,
    config: ShapeConfig = ShapeConfig(),
) -> ShapeResult:
    """Measure the galaxy at the centre of a sky-subtracted stamp.

    mask is True on pixels that belong to a neighbour, a bright star or a
    flagged region. psf is the image's own PSF at the same pixel scale.
    noise_seed sets the noise draws behind e_err and nothing else; derive it
    per galaxy with statistics.derive_seed.
    """
    image, invvar, mask, psf = _validated(image, invvar, mask, psf)

    usable = invvar > 0
    if not usable.any():
        return ShapeResult(ShapeStatus.MASKED)

    found = _corrected_moments(image, psf)
    if found is None:
        return ShapeResult(ShapeStatus.NO_MOMENTS)
    moments, centre = found
    radii = light_radii(image, centre, config)
    if radii is None:
        return ShapeResult(ShapeStatus.TRUNCATED)
    aperture = radii[2]

    inside = _pixel_radii(image.shape, centre) <= aperture
    if (mask | ~usable)[inside].any():
        return ShapeResult(ShapeStatus.MASKED)
    if moments.resolution_factor < config.min_resolution:
        return ShapeResult(ShapeStatus.UNRESOLVED)

    distortion = _distortion(moments)
    if distortion >= 1:
        return ShapeResult(ShapeStatus.UNPHYSICAL)
    unblurred = _unblurred_radii(image, centre, psf, aperture, config)
    if unblurred is None:
        return ShapeResult(ShapeStatus.NO_PROFILE)
    r50, r90, _ = unblurred
    angle = math.atan2(moments.corrected_e2, moments.corrected_e1) / 2
    return ShapeResult(
        status=ShapeStatus.OK,
        e=_eccentricity(distortion),
        e_err=_eccentricity_error(image, invvar, psf, noise_seed, config),
        q=math.sqrt((1 - distortion) / (1 + distortion)),
        position_angle_deg=math.degrees(angle) % 180,
        r_e_arcsec=r50 * config.pixel_scale,
        c=r90 / r50,
        resolution=moments.resolution_factor,
        snr=float(image[inside].sum() / math.sqrt((1 / invvar[inside]).sum())),
    )


def _distortion(moments):
    """Return (1 - q^2) / (1 + q^2) after PSF correction."""
    return math.hypot(moments.corrected_e1, moments.corrected_e2)


def _eccentricity(distortion):
    """Return sqrt(1 - q^2)."""
    return math.sqrt(2 * distortion / (1 + distortion))


def _eccentricity_error(image, invvar, psf, noise_seed, config):
    """Return the scatter of e when noise of the image's own level is added again.

    GalSim's corrected_shape_err is not used: in simulations it was 1.3 to 4.5
    times smaller than the real scatter, depending on the galaxy profile.
    Returns None if fewer than half of the noisy copies can be measured.
    """
    sigma = np.zeros_like(invvar)
    np.divide(1.0, np.sqrt(invvar), out=sigma, where=invvar > 0)
    rng = np.random.default_rng(noise_seed)
    values = []
    for _ in range(config.noise_realizations):
        found = _corrected_moments(image + sigma * rng.standard_normal(image.shape), psf)
        if found is not None and _distortion(found[0]) < 1:
            values.append(_eccentricity(_distortion(found[0])))
    if len(values) < max(2, config.noise_realizations / 2):
        return None
    return float(np.std(values, ddof=1))


def growth_curve(
    image: np.ndarray, centre: tuple[float, float], radii: np.ndarray
) -> np.ndarray:
    """Return the light inside circles of the given radii, in pixels, about (x, y)."""
    offsets = (np.arange(SUBPIXELS) + 0.5) / SUBPIXELS - 0.5
    x = (np.arange(image.shape[1])[:, None] + offsets).ravel() - centre[0]
    y = (np.arange(image.shape[0])[:, None] + offsets).ravel() - centre[1]
    distance = np.hypot(x[None, :], y[:, None])
    light = np.repeat(np.repeat(image, SUBPIXELS, 0), SUBPIXELS, 1) / SUBPIXELS**2
    bins = np.searchsorted(radii, distance.ravel(), side="left")
    per_ring = np.bincount(bins, weights=light.ravel(), minlength=len(radii) + 1)
    return np.cumsum(per_ring)[: len(radii)]


def petrosian_radius(
    image: np.ndarray, centre: tuple[float, float], config: ShapeConfig
) -> float | None:
    """Return r_P in pixels, or None if it is not reached inside the stamp.

    r_P is the smallest radius where the mean surface brightness in the
    annulus 0.8 r to 1.25 r falls to petrosian_ratio of the mean inside r
    (the SDSS definition).
    """
    radii = _radius_grid(image.shape, centre)
    return _petrosian_from_curve(radii, growth_curve(image, centre, radii), config)


def light_radii(image, centre, config):
    """Return (r50, r90, aperture) in pixels, as observed.

    None means that the aperture does not fit in the stamp.
    """
    radii = _radius_grid(image.shape, centre)
    if len(radii) == 0:
        return None
    return _radii_from_curve(radii, growth_curve(image, centre, radii), config)


def _unblurred_radii(image, centre, psf, aperture, config):
    """Return (r50, r90, aperture) in pixels with the PSF removed, or None."""
    psf_centre = _light_centre(psf)
    psf_edge = _radius_grid(psf.shape, psf_centre)[-1]
    psf_widths, psf_light = _gaussian_profile(psf, psf_centre, psf_edge)
    psf_light = psf_light / psf_light.sum()
    widths, light = _gaussian_profile(image, centre, aperture, psf_widths, psf_light)
    radii = _radius_grid(image.shape, centre)
    return _radii_from_curve(radii, _gaussian_light(radii, widths) @ light, config)


def _gaussian_profile(image, centre, edge, psf_widths=(0.0,), psf_light=(1.0,)):
    """Fit the light inside edge with circular Gaussians blurred by the PSF.

    Returns (widths, light) of the Gaussians before blurring. The light is
    never negative, which keeps the deblurring stable. Circular apertures
    average over angle, so an elongated PSF enters as its angular average.
    """
    count = 2 + math.ceil(math.log(2 * edge) / math.log(GAUSSIAN_STEP))
    widths = np.geomspace(0.5, edge, count)
    # The first ring is wide because light inside about a pixel depends on the
    # pixel grid; narrower ones gave 9% errors in c for compact spheroids.
    radii = np.arange(1.5, edge + 0.5, 0.5)
    # Sky noise in a ring grows as the square root of its area.
    noise = np.sqrt(np.diff(np.square(radii), prepend=0.0))
    rings = np.diff(growth_curve(image, centre, radii), prepend=0.0)
    model = sum(
        share * _gaussian_light(radii, np.hypot(widths, psf_width))
        for psf_width, share in zip(psf_widths, psf_light)
    )
    model = np.diff(model, axis=0, prepend=0.0)
    light, _ = nnls(model / noise[:, None], rings / noise)
    return widths, light


def _gaussian_light(radii, widths):
    """Light inside each radius (rows) for unit Gaussians of each width (columns)."""
    return -np.expm1(-0.5 * np.square(radii[:, None] / widths[None, :]))


def _light_centre(image):
    y, x = np.indices(image.shape)
    total = image.sum()
    return float((x * image).sum() / total), float((y * image).sum() / total)


def _radii_from_curve(radii, curve, config):
    petrosian = _petrosian_from_curve(radii, curve, config)
    if petrosian is None:
        return None
    aperture = config.petrosian_factor * petrosian
    if aperture > radii[-1]:
        return None
    total = _interpolate(aperture, radii, curve)
    r50 = _first_crossing(radii, curve - 0.5 * total)
    r90 = _first_crossing(radii, curve - 0.9 * total)
    return r50, r90, aperture


def _petrosian_from_curve(radii, curve, config):
    inside = (radii >= 1.0) & (1.25 * radii <= radii[-1]) if len(radii) else []
    r = radii[inside]
    if len(r) == 0:
        return None
    ring = _interpolate(1.25 * r, radii, curve) - _interpolate(0.8 * r, radii, curve)
    ring_brightness = ring / (np.pi * (1.25**2 - 0.8**2) * r**2)
    mean_brightness = curve[inside] / (np.pi * r**2)
    if mean_brightness[0] <= 0:
        return None
    return _first_crossing(
        r, config.petrosian_ratio * mean_brightness - ring_brightness
    )


def _first_crossing(x, values):
    """Return where values first rise through zero, or None."""
    above = np.flatnonzero(values >= 0)
    if len(above) == 0:
        return None
    index = above[0]
    if index == 0:
        return float(x[0])
    low, high = values[index - 1], values[index]
    fraction = -low / (high - low)
    return float(x[index - 1] + fraction * (x[index] - x[index - 1]))


def _interpolate(x, radii, curve):
    """Interpolate a growth curve in area, where it is linear for flat light."""
    return np.interp(np.square(x), np.square(radii), curve)


def _radius_grid(shape, centre):
    """Return radii every quarter pixel out to the nearest stamp edge."""
    x, y = centre
    edge = min(x, y, shape[1] - 1 - x, shape[0] - 1 - y) + 0.5
    return np.arange(0.25, edge, 0.25)


def _pixel_radii(shape, centre):
    y, x = np.indices(shape)
    return np.hypot(x - centre[0], y - centre[1])


def _corrected_moments(image, psf):
    """Return (PSF-corrected HSM shape, (x, y) centre), or None."""
    stamp = galsim.Image(image)
    params = galsim.hsm.HSMParams(max_mom2_iter=2000)
    # Large edge-on disks fail from GalSim's default starting size. Losing them
    # would narrow the spread of e, so larger starting sizes are tried in turn.
    for guess in (5.0, 10.0, 20.0, 40.0):
        observed = galsim.hsm.FindAdaptiveMom(
            stamp, guess_sig=guess, hsmparams=params, strict=False
        )
        if observed.error_message or observed.moments_status != 0:
            continue
        # EstimateShear does not report a centroid, so it is taken from here.
        corrected = galsim.hsm.EstimateShear(
            stamp,
            galsim.Image(psf),
            guess_sig_gal=observed.moments_sigma,
            guess_centroid=observed.moments_centroid,
            hsmparams=params,
            strict=False,
        )
        if corrected.error_message or corrected.correction_status != 0:
            continue
        # GalSim images start at pixel 1; the arrays here start at 0.
        centroid = observed.moments_centroid
        return corrected, (centroid.x - 1, centroid.y - 1)
    return None


def _validated(image, invvar, mask, psf):
    image = np.array(image, dtype=np.float64)
    invvar = np.array(invvar, dtype=np.float64)
    mask = np.array(mask, dtype=bool)
    psf = np.array(psf, dtype=np.float64)
    if image.ndim != 2 or psf.ndim != 2:
        raise ValueError("image and psf must be two-dimensional")
    if not image.shape == invvar.shape == mask.shape:
        raise ValueError("image, invvar and mask must have the same shape")
    if not all(np.isfinite(array).all() for array in (image, invvar, psf)):
        raise ValueError("image, invvar and psf must be finite")
    if (invvar < 0).any():
        raise ValueError("invvar must be non-negative")
    if psf.sum() <= 0:
        raise ValueError("psf must have positive total light")
    return image, invvar, mask, psf

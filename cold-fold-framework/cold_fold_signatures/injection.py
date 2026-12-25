"""Inject mock galaxies into survey images and test how well shapes are recovered.

Implements the machinery of the prereg's injection recovery test: a galaxy
with a known shape is blurred by the image's own PSF, added to the image, and
measured by the same code as a survey galaxy. The prereg requires a median
bias within 5% for e, R_e and c.

Only injected galaxies are measured, never the survey galaxies in the image.

Limits:
- The galaxy is blurred with the same star-built PSF that the measurement
  removes, so errors in that PSF do not show up in the recovery.
- The galaxy's own photon noise is not added. DR9's inverse variances do not
  give it, and it matters only for galaxies much brighter than the sky.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace

import galsim
import numpy as np

from .dr9 import Brick, BrickConfig, measure_source, star_psf
from .shapes import ShapeConfig, ShapeResult, ShapeStatus, light_radii

FEATURES = ("e", "r_e_arcsec", "c")
MAX_BIAS = 0.05  # prereg, null-model adequacy rules (14 Dec 2026)


@dataclass(frozen=True)
class MockGalaxy:
    """A noiseless, unblurred galaxy image in the middle of its stamp."""

    image: np.ndarray  # light per pixel, any units
    pixel_scale: float  # arcsec per pixel on the sky
    flux: float  # total light to inject, in nanomaggies


@dataclass(frozen=True)
class Recovery:
    """One injected galaxy: its true shape and the measured one."""

    truth: ShapeResult
    measured: ShapeResult


@dataclass(frozen=True)
class FeatureRecovery:
    """How well one feature is recovered over many injections."""

    injected: int
    measured: int
    median_bias: float | None  # median of measured / true - 1
    scatter: float | None  # half the 16th to 84th percentile range of the same

    @property
    def within_limit(self) -> bool:
        return self.median_bias is not None and abs(self.median_bias) <= MAX_BIAS


def inject(
    brick: Brick,
    galaxy: MockGalaxy,
    x: float,
    y: float,
    config: BrickConfig = BrickConfig(),
) -> tuple[Brick, int]:
    """Return a copy of the brick with the galaxy at pixel (x, y), and its objid."""
    _check(galaxy)
    height, width = brick.image.shape
    if not (0 <= x <= width - 1 and 0 <= y <= height - 1):
        raise ValueError("the position is outside the brick")
    psf = star_psf(brick, x, y, config)
    if psf is None:
        raise ValueError("there are too few stars to build the PSF")
    return _add(brick, galaxy, x, y, psf, config)


def recover(
    brick: Brick,
    galaxy: MockGalaxy,
    x: float,
    y: float,
    noise_seed: int,
    config: BrickConfig = BrickConfig(),
) -> Recovery:
    """Inject one galaxy, measure it as a survey galaxy, and return both shapes."""
    truth = true_shape(galaxy, config.shape)
    if star_psf(brick, x, y, config) is None:
        return Recovery(truth, ShapeResult(ShapeStatus.NO_PSF))
    injected, objid = inject(brick, galaxy, x, y, config)
    return Recovery(truth, measure_source(injected, objid, noise_seed, config))


def true_shape(galaxy: MockGalaxy, config: ShapeConfig = ShapeConfig()) -> ShapeResult:
    """Return e, R_e and c of the galaxy without blur or noise.

    R_e and c use the measurement's circular apertures and total light. e uses
    moments with an elliptical Gaussian weight whose size is fixed at R_e.
    Fully adaptive moments would shrink onto a sharp core, which simulations
    soften and so make rounder than the galaxy.
    """
    _check(galaxy)
    image = np.array(galaxy.image, dtype=np.float64)
    moments = None
    for guess in (5.0, 10.0, 20.0, 40.0):
        moments = galsim.hsm.FindAdaptiveMom(
            galsim.Image(image),
            guess_sig=guess,
            hsmparams=galsim.hsm.HSMParams(max_mom2_iter=2000),
            strict=False,
        )
        if not moments.error_message and moments.moments_status == 0:
            break
    else:
        raise ValueError("the mock galaxy has no adaptive moments")
    centroid = moments.moments_centroid  # GalSim counts pixels from 1
    radii = light_radii(image, (centroid.x - 1, centroid.y - 1), config)
    if radii is None:
        raise ValueError("the mock galaxy does not fit in its image")
    r50, r90, _ = radii
    q = _axis_ratio(image, centroid.x - 1, centroid.y - 1, r50)
    return ShapeResult(
        status=ShapeStatus.OK,
        e=float(np.sqrt(1 - q**2)),
        q=q,
        r_e_arcsec=r50 * galaxy.pixel_scale,
        c=r90 / r50,
    )


def _axis_ratio(image, x0, y0, size):
    """Return the axis ratio whose Gaussian weight of the given size matches itself."""
    y, x = np.indices(image.shape)
    x, y = x - x0, y - y0
    shape = np.eye(2)  # covariance of the weight, with unit determinant
    for _ in range(500):
        inverse = np.linalg.inv(shape) / size**2
        radius2 = inverse[0, 0] * x**2 + 2 * inverse[0, 1] * x * y + inverse[1, 1] * y**2
        light = image * np.exp(-radius2 / 2)
        xy = (light * x * y).sum()
        moments = np.array([[(light * x**2).sum(), xy], [xy, (light * y**2).sum()]])
        determinant = np.linalg.det(moments)
        if not determinant > 0:
            break
        updated = moments / np.sqrt(determinant)
        change = np.abs(updated - shape).max()
        shape = updated
        if change < 1e-5:
            minor, major = np.linalg.eigvalsh(shape)
            return float(np.sqrt(minor / major))
    raise ValueError("the mock galaxy's axis ratio did not converge")


def random_position(brick: Brick, seed: int, margin: int = 0) -> tuple[float, float]:
    """Return a uniformly random pixel position; derive the seed per galaxy.

    Flagged and crowded places are not avoided. The measurement excludes them,
    as it does for survey galaxies. For a brick from read_extended_brick, give
    its margin, so that positions fall in the brick itself.
    """
    height, width = brick.image.shape
    x, y = np.random.default_rng(seed).uniform(
        (margin, margin), (width - 1 - margin, height - 1 - margin)
    )
    return float(x), float(y)


def recovery_bias(
    recoveries: Iterable[Recovery], min_snr: float = 0.0
) -> dict[str, FeatureRecovery]:
    """Summarise recovery of each feature for galaxies at or above min_snr."""
    recoveries = list(recoveries)
    kept = [
        r
        for r in recoveries
        if r.measured.status is ShapeStatus.OK and r.measured.snr >= min_snr
    ]
    summary = {}
    for feature in FEATURES:
        errors = [
            getattr(r.measured, feature) / getattr(r.truth, feature) - 1 for r in kept
        ]
        median = scatter = None
        if errors:
            low, median, high = (float(v) for v in np.percentile(errors, (16, 50, 84)))
            scatter = (high - low) / 2
        summary[feature] = FeatureRecovery(len(recoveries), len(kept), median, scatter)
    return summary


def _add(brick, galaxy, x, y, psf, config):
    scale = config.shape.pixel_scale
    light = galsim.InterpolatedImage(
        galsim.Image(np.array(galaxy.image, dtype=np.float64)),
        scale=galaxy.pixel_scale,
        flux=galaxy.flux,
    )
    blur = galsim.InterpolatedImage(galsim.Image(psf), scale=scale, flux=1.0)
    # Large enough for the whole blurred galaxy; the default would cut its wings.
    extent = max(galaxy.image.shape) * galaxy.pixel_scale / scale
    size = int(np.ceil(extent)) + psf.shape[0]
    stamp = galsim.Convolve(light, blur).drawImage(
        nx=size,
        ny=size,
        scale=scale,
        center=galsim.PositionD(x + 1, y + 1),
        method="no_pixel",  # the star-built PSF already includes the pixel
        dtype=float,
    )
    image = galsim.Image(brick.image.copy())
    overlap = stamp.bounds & image.bounds
    image[overlap] += stamp[overlap]

    row = np.zeros(1, dtype=brick.sources.dtype)
    objid = int(brick.sources["objid"].max()) + 1
    row["objid"], row["bx"], row["by"] = objid, x, y
    row["type"], row["flux_r"], row["brick_primary"] = "SER", galaxy.flux, True
    sources = np.concatenate([brick.sources, row]).view(np.recarray)
    return replace(brick, image=image.array, sources=sources), objid


def _check(galaxy):
    image = np.asarray(galaxy.image)
    if image.ndim != 2 or not np.isfinite(image).all() or image.sum() <= 0:
        raise ValueError("the mock image must be 2-D, finite and have positive light")
    if not (galaxy.pixel_scale > 0 and galaxy.flux > 0):
        raise ValueError("the mock pixel scale and flux must be positive")

"""Read Legacy Surveys DR9 coadds and hand postage stamps to the shape pipeline.

One brick is four compressed images (image, invvar, psfsize, maskbits) and a
Tractor catalogue, at the paths given on https://www.legacysurvey.org/dr9/files/.
The root is a local copy of dr9/north or dr9/south. Nothing is downloaded.

The catalogue supplies positions, star/galaxy type and flux, used to find
stars and neighbours. No catalogue shape enters a measurement (prereg A1).

DR9 publishes the size of the coadd PSF but not its image, so the PSF is
built from stars in the same coadd, as the prereg's shape amendment says.

Real survey galaxies must not be measured before the pipeline is frozen.
The star minimum, neighbour limit and flag choices are working settings,
accepted by the author on 25 Dec 2026 for the mock tests and not yet frozen.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import galsim
import numpy as np
from astropy.io import fits
from scipy import ndimage

from .shapes import ShapeConfig, ShapeResult, ShapeStatus, measure_shape

# MASKBITS, https://www.legacysurvey.org/dr9/bitmasks/. Left out on purpose:
# NPRIMARY (0, a bookkeeping edge), the g, z and WISE bits (2, 4, 5, 7, 8, 9),
# and GALAXY (12), which covers the large galaxies themselves.
EXCLUDED_BITS = {
    "BRIGHT": 1,
    "SATUR_R": 3,
    "ALLMASK_R": 6,
    "BAILOUT": 10,
    "MEDIUM": 11,
    "CLUSTER": 13,
}


@dataclass(frozen=True)
class BrickConfig:
    """Stamp, star and neighbour settings, to be frozen before unblinding."""

    shape: ShapeConfig = field(default_factory=ShapeConfig)
    stamp_half_sizes: tuple[int, ...] = (150, 300, 600)  # pixels, tried in turn
    neighbour_flux_ratio: float = 0.05  # fainter neighbours are ignored
    star_min_snr: float = 100.0
    star_neighbour_flux_ratio: float = 0.01
    min_stars: int = 5
    max_stars: int = 30  # the nearest ones
    psf_half_size: int = 31  # pixels


@dataclass(frozen=True)
class Brick:
    """One DR9 brick in the r band. Pixel (x, y) is array element [y, x]."""

    name: str
    image: np.ndarray  # nanomaggies per pixel, sky-subtracted
    invvar: np.ndarray  # 1 / nanomaggies^2
    maskbits: np.ndarray
    psfsize: np.ndarray  # PSF FWHM in arcsec
    sources: np.ndarray  # Tractor rows, without DUP entries

    @property
    def flagged(self) -> np.ndarray:
        """True where a pixel cannot be used for r-band shapes."""
        bits = sum(1 << bit for bit in EXCLUDED_BITS.values())
        return (self.maskbits & bits) != 0


def coadd_path(root: Path | str, brick: str, product: str) -> Path:
    """Return the path of a coadd product such as "image-r" or "maskbits"."""
    _check_brick_name(brick)
    name = f"legacysurvey-{brick}-{product}.fits.fz"
    return Path(root) / "coadd" / brick[:3] / brick / name


def tractor_path(root: Path | str, brick: str) -> Path:
    """Return the path of the brick's Tractor catalogue."""
    _check_brick_name(brick)
    return Path(root) / "tractor" / brick[:3] / f"tractor-{brick}.fits"


def read_brick(root: Path | str, name: str, config: ShapeConfig = ShapeConfig()) -> Brick:
    """Read one brick from a local copy of dr9/north or dr9/south."""
    planes = {
        product: _read_plane(coadd_path(root, name, product), config.pixel_scale)
        for product in ("image-r", "invvar-r", "psfsize-r", "maskbits")
    }
    if len({plane.shape for plane in planes.values()}) != 1:
        raise ValueError(f"the images of brick {name} differ in size")
    with fits.open(tractor_path(root, name)) as hdus:
        table = hdus[1].data
        columns = (
            "objid", "bx", "by", "type", "flux_r", "flux_ivar_r", "brick_primary",
        )  # fmt: skip
        sources = np.rec.fromarrays([table[c] for c in columns], names=columns)
    return Brick(
        name=name,
        image=planes["image-r"].astype(np.float64),
        # DR9 compresses invvar with loss, which can turn a 0 slightly negative.
        invvar=np.maximum(planes["invvar-r"].astype(np.float64), 0.0),
        maskbits=planes["maskbits"].astype(np.int64),
        psfsize=planes["psfsize-r"].astype(np.float64),
        sources=sources[np.char.strip(sources["type"]) != "DUP"],
    )


def measure_source(
    brick: Brick, objid: int, noise_seed: int, config: BrickConfig = BrickConfig()
) -> ShapeResult:
    """Measure one catalogued galaxy of the brick."""
    rows = brick.sources[brick.sources["objid"] == objid]
    if len(rows) != 1:
        raise ValueError(f"brick {brick.name} has no single source {objid}")
    source = rows[0]
    if source["type"].strip() == "PSF":
        raise ValueError(f"source {objid} of brick {brick.name} is a star")
    x, y = float(source["bx"]), float(source["by"])

    psf = star_psf(brick, x, y, config)
    if psf is None:
        return ShapeResult(ShapeStatus.NO_PSF)
    unusable = brick.flagged | _neighbour_mask(brick, source, config)

    result = ShapeResult(ShapeStatus.TRUNCATED)
    for half_size in config.stamp_half_sizes:
        window = _window(brick.image.shape, x, y, half_size)
        if window is None:
            break
        result = measure_shape(
            brick.image[window],
            brick.invvar[window],
            unusable[window],
            psf,
            noise_seed,
            config.shape,
        )
        if result.status is not ShapeStatus.TRUNCATED:
            break
    return result


def star_psf(
    brick: Brick, x: float, y: float, config: BrickConfig = BrickConfig()
) -> np.ndarray | None:
    """Return the PSF near (x, y): the median of nearby stars, unit total light.

    Stars are bright, unflagged and isolated. Returns None if there are fewer
    than min_stars.
    """
    sources = brick.sources
    snr = sources["flux_r"] * np.sqrt(sources["flux_ivar_r"])
    is_star = (np.char.strip(sources["type"]) == "PSF") & (snr >= config.star_min_snr)
    stars = sources[is_star]
    distance = np.hypot(stars["bx"] - x, stars["by"] - y)
    unusable = brick.flagged | (brick.invvar <= 0)
    stamps = []
    for index in np.argsort(distance, kind="stable"):
        stamp = _star_stamp(brick, stars[index], unusable, config)
        if stamp is not None:
            stamps.append(stamp)
        if len(stamps) == config.max_stars:
            break
    if len(stamps) < config.min_stars:
        return None
    psf = np.median(stamps, axis=0)
    return psf / psf.sum()


def _star_stamp(brick, star, unusable, config):
    """Return a star recentred on the middle pixel with unit light, or None."""
    x, y = float(star["bx"]), float(star["by"])
    half_size = config.psf_half_size
    window = _window(brick.image.shape, x, y, half_size)
    if window is None or unusable[window].any():
        return None
    near = (
        (np.abs(brick.sources["bx"] - x) <= half_size)
        & (np.abs(brick.sources["by"] - y) <= half_size)
        & (brick.sources["objid"] != star["objid"])
    )
    limit = config.star_neighbour_flux_ratio * star["flux_r"]
    if (brick.sources["flux_r"][near] > limit).any():
        return None
    stamp = brick.image[window]
    moments = galsim.hsm.FindAdaptiveMom(galsim.Image(stamp.copy()), strict=False)
    if moments.error_message or moments.moments_status != 0:
        return None
    centroid = moments.moments_centroid  # GalSim counts pixels from 1
    shift = (half_size + 1 - centroid.y, half_size + 1 - centroid.x)
    stamp = ndimage.shift(stamp, shift, order=5, mode="nearest")
    return stamp / stamp.sum()


def _neighbour_mask(brick, source, config):
    """Mark a disc one PSF FWHM in radius on every neighbour that matters."""
    limit = config.neighbour_flux_ratio * source["flux_r"]
    others = brick.sources[
        (brick.sources["objid"] != source["objid"]) & (brick.sources["flux_r"] > limit)
    ]
    mask = np.zeros(brick.image.shape, dtype=bool)
    height, width = mask.shape
    for other in others:
        x, y = float(other["bx"]), float(other["by"])
        column = min(max(round(x), 0), width - 1)
        row = min(max(round(y), 0), height - 1)
        radius = max(brick.psfsize[row, column] / config.shape.pixel_scale, 1.0)
        reach = int(radius) + 1
        rows = slice(max(row - reach, 0), row + reach + 1)
        columns = slice(max(column - reach, 0), column + reach + 1)
        yy, xx = np.arange(height)[rows, None], np.arange(width)[None, columns]
        mask[rows, columns] |= np.hypot(xx - x, yy - y) <= radius
    return mask


def _window(shape, x, y, half_size):
    """Return the slices of a square stamp centred on (x, y), or None at an edge."""
    column, row = round(x), round(y)
    if min(column, row) < half_size:
        return None
    if column + half_size >= shape[1] or row + half_size >= shape[0]:
        return None
    return (
        slice(row - half_size, row + half_size + 1),
        slice(column - half_size, column + half_size + 1),
    )


def _read_plane(path, pixel_scale):
    """Return the image in HDU 1, which is where DR9's compressed files keep it."""
    with fits.open(path) as hdus:
        header = hdus[1].header
        scale = abs(header["CD2_2"]) * 3600
        if abs(scale - pixel_scale) > 1e-3 * pixel_scale:
            raise ValueError(f"{path.name} has pixel scale {scale:.4f} arcsec")
        return np.array(hdus[1].data)


def _check_brick_name(brick):
    if not re.fullmatch(r"\d{4}[pm]\d{3}", brick):
        raise ValueError(f"not a DR9 brick name: {brick!r}")

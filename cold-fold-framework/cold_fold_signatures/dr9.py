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
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path

import galsim
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy import ndimage

from .shapes import ShapeConfig, ShapeResult, ShapeStatus, measure_shape

# MASKBITS, https://www.legacysurvey.org/dr9/bitmasks/. Left out on purpose:
# NPRIMARY (0, a bookkeeping edge), the g, z and WISE bits (2, 4, 5, 7, 8, 9),
# and GALAXY (12), which covers the large galaxies themselves.
NPRIMARY = 1  # value of bit 0: the pixel belongs to a neighbouring brick
EXCLUDED_BITS = {
    "BRIGHT": 1,
    "SATUR_R": 3,
    "ALLMASK_R": 6,
    "BAILOUT": 10,
    "MEDIUM": 11,
    "CLUSTER": 13,
}


MARGIN = 600  # pixels added around a brick, enough for the largest stamp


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
    wcs: WCS | None = None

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
    planes = {}
    for product in ("image-r", "invvar-r", "psfsize-r", "maskbits"):
        path = coadd_path(root, name, product)
        planes[product], header = _read_plane(path, config.pixel_scale)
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
        wcs=WCS(header),
    )


def neighbour_names(table: Path | str, name: str, margin: int = MARGIN) -> list[str]:
    """Return the bricks within margin pixels of a brick, from survey-bricks.fits.gz.

    A brick's boundaries in that table are those of the area it owns.
    """
    _check_brick_name(name)
    with fits.open(table) as hdus:
        data = hdus[1].data
        names = np.char.strip(np.asarray(data["BRICKNAME"], dtype=str))
        ra1, ra2, dec1, dec2 = (
            np.asarray(data[c], dtype=float) for c in ("RA1", "RA2", "DEC1", "DEC2")
        )
    found = np.flatnonzero(names == name)
    if len(found) != 1:
        raise ValueError(f"brick {name} is not in the brick table")
    i = found[0]
    reach = margin * ShapeConfig().pixel_scale / 3600
    highest = min(max(abs(dec1[i]), abs(dec2[i])) + reach, 89.9)
    reach_ra = reach / np.cos(np.radians(highest))
    centre, half = (ra1 + ra2) / 2, (ra2 - ra1) / 2
    separation = np.abs((centre - centre[i] + 180) % 360 - 180)
    near = (
        (separation <= half + half[i] + reach_ra)
        & (dec1 <= dec2[i] + reach)
        & (dec2 >= dec1[i] - reach)
    )
    near[i] = False
    return sorted(names[near].tolist())


def read_extended_brick(
    root: Path | str,
    name: str,
    neighbours: Iterable[str],
    margin: int = MARGIN,
    config: ShapeConfig = ShapeConfig(),
) -> Brick:
    """Read a brick and continue it by margin pixels into its neighbours.

    The brick's own pixels are kept as they are. Beyond its edge, each pixel
    is resampled from the brick that owns it, because every brick has its own
    projection. Sky that no given neighbour owns has zero weight, so a galaxy
    whose aperture reaches it is excluded.

    Pixel positions in the result, including bx and by, are shifted by margin.
    Neighbours' sources get new objids and are not brick_primary: they count
    as neighbours and PSF stars, but are measured in their own brick.
    """
    brick = read_brick(root, name, config)
    height, width = brick.image.shape
    wcs = brick.wcs.deepcopy()
    wcs.wcs.crpix += margin

    def pad(plane):
        return np.pad(plane, margin)

    sources = brick.sources.copy()
    sources["bx"] += margin
    sources["by"] += margin
    extended = replace(
        brick,
        image=pad(brick.image),
        invvar=pad(brick.invvar),
        maskbits=pad(brick.maskbits),
        psfsize=pad(brick.psfsize),
        sources=sources,
        wcs=wcs,
    )
    empty = np.ones(extended.image.shape, dtype=bool)
    empty[margin : margin + height, margin : margin + width] = False
    outside = empty.copy()
    for neighbour in sorted(neighbours):
        extended = _add_neighbour(
            extended, read_brick(root, neighbour, config), empty, outside
        )
    return extended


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
    if not source["brick_primary"]:
        raise ValueError(f"source {objid} of {brick.name} belongs to another brick")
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


def _add_neighbour(brick, other, empty, outside):
    """Fill the empty pixels that the other brick owns, and add its sources.

    Only sources outside the first brick's own image are added, because its
    own catalogue already lists those inside. Updates the brick's planes and the mask of empty pixels in place.
    """
    height, width = other.image.shape
    corners = np.array([[0, 0], [0, height - 1], [width - 1, 0], [width - 1, height - 1]])
    corners = brick.wcs.all_world2pix(other.wcs.all_pix2world(corners, 0), 0)
    first = np.maximum(np.floor(corners.min(axis=0)).astype(int) - 2, 0)
    last = np.minimum(
        np.ceil(corners.max(axis=0)).astype(int) + 3, empty.shape[::-1]
    )
    rows, columns = np.nonzero(empty[first[1] : last[1], first[0] : last[0]])
    rows, columns = rows + first[1], columns + first[0]
    world = brick.wcs.all_pix2world(columns, rows, 0)
    x, y = other.wcs.all_world2pix(*world, 0)
    # One pixel of slack, so that no gap opens between two owners.
    owned = ndimage.binary_dilation((other.maskbits & NPRIMARY) == 0, np.ones((3, 3)))
    inside = (x >= 0) & (x <= width - 1) & (y >= 0) & (y <= height - 1)
    rows, columns, x, y = (v[inside] for v in (rows, columns, x, y))
    nearest = (np.rint(y).astype(int), np.rint(x).astype(int))
    keep = owned[nearest]
    rows, columns, x, y = (v[keep] for v in (rows, columns, x, y))
    nearest = tuple(v[keep] for v in nearest)

    target = (rows, columns)
    brick.image[target] = ndimage.map_coordinates(
        other.image, (y, x), order=5, mode="nearest"
    )
    for name in ("invvar", "maskbits", "psfsize"):
        getattr(brick, name)[target] = getattr(other, name)[nearest]
    empty[target] = False

    sources = other.sources[other.sources["brick_primary"]].copy()
    world = other.wcs.all_pix2world(sources["bx"], sources["by"], 0)
    sources["bx"], sources["by"] = brick.wcs.all_world2pix(*world, 0)
    column, row = np.rint(sources["bx"]).astype(int), np.rint(sources["by"]).astype(int)
    height, width = outside.shape
    wanted = (column >= 0) & (column < width) & (row >= 0) & (row < height)
    wanted[wanted] = outside[row[wanted], column[wanted]]
    sources = sources[wanted]
    sources["objid"] = np.arange(len(sources)) + brick.sources["objid"].max() + 1
    sources["brick_primary"] = False
    combined = np.concatenate([brick.sources, sources]).view(np.recarray)
    return replace(brick, sources=combined)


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
    """Return the image and header of HDU 1, where DR9's compressed files keep them."""
    with fits.open(path) as hdus:
        header = hdus[1].header
        scale = abs(header["CD2_2"]) * 3600
        if abs(scale - pixel_scale) > 1e-3 * pixel_scale:
            raise ValueError(f"{path.name} has pixel scale {scale:.4f} arcsec")
        return np.array(hdus[1].data), header.copy()


def _check_brick_name(brick):
    if not re.fullmatch(r"\d{4}[pm]\d{3}", brick):
        raise ValueError(f"not a DR9 brick name: {brick!r}")

"""Tests of joining neighbouring bricks (blocker B06), on made-up skies.

Two bricks see the same simulated sky, each on its own projection. No survey
pixels are used.
"""

import math

import numpy as np
import pytest

galsim = pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from astropy.io import fits  # noqa: E402
from astropy.wcs import WCS  # noqa: E402

from cold_fold_signatures.dr9 import (  # noqa: E402
    coadd_path,
    measure_source,
    neighbour_names,
    read_brick,
    read_extended_brick,
    tractor_path,
)
from cold_fold_signatures.shapes import ShapeStatus  # noqa: E402

SIZE = 900
STEP = 780  # pixels between brick centres, so 120 pixels overlap
SCALE = 0.262
SIGMA = 0.004
MARGIN = 300
DEC = 30.0
STEP_RA = STEP * SCALE / 3600 / math.cos(math.radians(DEC))
# West is at larger x, so the second brick is at smaller RA.
CENTRES = {"1500p300": 150.0, "1499p300": 150.0 - STEP_RA}
HOME, NEXT = CENTRES
PSF = galsim.Moffat(beta=3.0, fwhm=1.2)
GALAXY = (820.0, 450.0)  # in HOME pixels: owned by HOME, 80 from its edge
RADIUS = 6.0  # arcsec, so its aperture of about 95 pixels crosses the edge
STARS = [
    (100, 120), (300, 700), (450, 200), (600, 650), (700, 150), (680, 800),
    (1000, 200), (1150, 700), (1300, 400), (1450, 150), (1400, 750), (1100, 480),
]  # fmt: skip


def brick_wcs(ra):
    wcs = WCS(naxis=2)
    wcs.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    wcs.wcs.crval = [ra, DEC]
    wcs.wcs.crpix = [SIZE / 2 + 0.5] * 2
    wcs.wcs.cd = [[-SCALE / 3600, 0], [0, SCALE / 3600]]
    return wcs


def write_sky(root, names=(HOME, NEXT), extra=(), bits=(), radius=RADIUS):
    """Write the bricks. Positions are in HOME pixels; bits are (x, y, bit) in NEXT."""
    galaxy = galsim.Exponential(half_light_radius=radius, flux=1000.0)
    galaxy = galaxy.shear(q=0.6, beta=30 * galsim.degrees)
    objects = [(*GALAXY, "EXP", 1000.0, galsim.Convolve(galaxy, PSF))]
    objects += [(x, y, "PSF", 100.0, PSF.withFlux(100.0)) for x, y in STARS]
    objects += [(x, y, "REX", f, PSF.withFlux(f)) for x, y, f in extra]
    home = brick_wcs(CENTRES[HOME])
    for number, name in enumerate(names):
        wcs = brick_wcs(CENTRES[name])
        image = galsim.ImageD(SIZE, SIZE)
        rows = []
        low, high = SIZE / 2 - STEP / 2, SIZE / 2 + STEP / 2
        for x, y, kind, light, profile in objects:
            bx, by = (float(v) for v in wcs.all_world2pix(*home.all_pix2world(x, y, 0), 0))
            if not (-100 < bx < SIZE + 100 and -100 < by < SIZE + 100):
                continue
            centre = galsim.PositionD(bx + 1, by + 1)
            stamp = profile.drawImage(nx=601, ny=601, center=centre, scale=SCALE)
            overlap = stamp.bounds & image.bounds
            if overlap.isDefined():
                image[overlap] += stamp[overlap]
            if 0 <= bx < SIZE and 0 <= by < SIZE:
                rows.append(
                    (len(rows), bx, by, kind, light, SIGMA**-2 / 50, low <= bx < high)
                )
        noise = np.random.default_rng(number).normal(0, SIGMA, (SIZE, SIZE))
        column = np.arange(SIZE)
        mask = np.zeros((SIZE, SIZE), dtype=np.int16)
        mask[:, (column < low) | (column >= high)] = 1
        if name == NEXT:
            for x, y, bit in bits:
                mask[y, x] |= 1 << bit
        planes = {
            "image-r": (image.array + noise).astype("f4"),
            "invvar-r": np.full((SIZE, SIZE), SIGMA**-2, "f4"),
            "psfsize-r": np.full((SIZE, SIZE), 1.2, "f4"),
            "maskbits": mask,
        }
        head = wcs.to_header()
        for key in [k for k in head if k.startswith(("PC", "CDELT"))]:
            del head[key]
        head["CD1_1"], head["CD1_2"] = -SCALE / 3600, 0.0
        head["CD2_1"], head["CD2_2"] = 0.0, SCALE / 3600
        for product, data in planes.items():
            path = coadd_path(root, name, product)
            path.parent.mkdir(parents=True, exist_ok=True)
            fits.HDUList(
                [
                    fits.PrimaryHDU(),
                    fits.CompImageHDU(data, head, compression_type="GZIP_1"),
                ]
            ).writeto(path)
        columns = [
            ("objid", "i4"), ("bx", "f4"), ("by", "f4"), ("type", "S3"),
            ("flux_r", "f4"), ("flux_ivar_r", "f4"), ("brick_primary", "?"),
        ]  # fmt: skip
        path = tractor_path(root, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        fits.BinTableHDU(np.array(rows, dtype=columns)).writeto(path)


def write_brick_table(path, rows):
    columns = [
        ("BRICKNAME", "S8"), ("RA1", "f8"), ("RA2", "f8"), ("DEC1", "f8"), ("DEC2", "f8"),
    ]  # fmt: skip
    fits.BinTableHDU(np.array(rows, dtype=columns)).writeto(path)
    return path


@pytest.fixture(scope="module")
def sky(tmp_path_factory):
    root = tmp_path_factory.mktemp("south")
    write_sky(root)
    return root


@pytest.fixture(scope="module")
def joined(sky):
    return read_extended_brick(sky, HOME, [NEXT], margin=MARGIN)


def test_an_edge_galaxy_is_measured_only_once_bricks_are_joined(sky, joined):
    alone = measure_source(read_brick(sky, HOME), 0, 1)
    assert alone.status is ShapeStatus.TRUNCATED
    result = measure_source(joined, 0, 1)
    assert result.status is ShapeStatus.OK
    assert result.e == pytest.approx(0.8, rel=0.03)
    # Circular r50 of the same disk, from an image with no edge.
    assert result.r_e_arcsec == pytest.approx(6.0, rel=0.08)
    assert result.c == pytest.approx(2.35, rel=0.05)


def test_the_bricks_own_pixels_are_unchanged(sky, joined):
    own = (slice(MARGIN, MARGIN + SIZE),) * 2
    alone = read_brick(sky, HOME)
    assert np.array_equal(joined.image[own], alone.image)
    assert np.array_equal(joined.invvar[own], alone.invvar)
    assert np.array_equal(joined.maskbits[own], alone.maskbits)


def test_neighbour_light_lands_in_the_right_place(joined):
    # A star owned by the neighbour, 100 pixels beyond the edge.
    x, y = 1000 + MARGIN, 200 + MARGIN
    stamp = joined.image[y - 20 : y + 21, x - 20 : x + 21]
    truth = PSF.withFlux(100.0).drawImage(nx=41, ny=41, scale=SCALE).array
    assert np.abs(stamp - truth).max() < 0.01 * truth.max()


def test_neighbour_sources_are_added_once_at_the_right_place(joined):
    sources = joined.sources
    near = np.hypot(sources["bx"] - 1000 - MARGIN, sources["by"] - 200 - MARGIN) < 1
    assert near.sum() == 1
    assert len(set(sources["objid"])) == len(sources)
    # The galaxy is in the overlap, so both catalogues list it.
    at_galaxy = np.hypot(
        sources["bx"] - GALAXY[0] - MARGIN, sources["by"] - GALAXY[1] - MARGIN
    )
    assert (at_galaxy < 1).sum() == 1


def test_sky_without_a_brick_stays_unusable(joined):
    assert (joined.invvar[: MARGIN - 5] == 0).all()
    assert (joined.invvar[MARGIN + 5 : MARGIN + SIZE - 5, MARGIN + SIZE :] > 0).all()


def test_a_galaxy_reaching_sky_without_a_brick_is_excluded(sky):
    alone = read_extended_brick(sky, HOME, [], margin=MARGIN)
    assert measure_source(alone, 0, 1).status is ShapeStatus.MASKED


def test_a_galaxy_complete_inside_its_brick_needs_no_neighbour(tmp_path):
    write_sky(tmp_path, names=[HOME], radius=3.0)
    alone = read_extended_brick(tmp_path, HOME, [], margin=MARGIN)
    result = measure_source(alone, 0, 1)
    assert result.status is ShapeStatus.OK
    assert result.e == pytest.approx(0.8, rel=0.03)


def test_a_flag_in_the_neighbour_excludes(tmp_path):
    # HOME pixel (905, 450) is just past the edge, inside the aperture.
    write_sky(tmp_path, bits=[(905 - STEP, y, 3) for y in range(448, 453)])
    brick = read_extended_brick(tmp_path, HOME, [NEXT], margin=MARGIN)
    assert measure_source(brick, 0, 1).status is ShapeStatus.MASKED


def test_a_neighbouring_source_across_the_edge_excludes(tmp_path):
    write_sky(tmp_path, extra=[(907.0, 450.0, 200.0)])
    brick = read_extended_brick(tmp_path, HOME, [NEXT], margin=MARGIN)
    assert measure_source(brick, 0, 1).status is ShapeStatus.MASKED


def test_a_source_belongs_to_one_brick_only(sky):
    # NEXT also lists the galaxy, but HOME owns it.
    neighbour = read_brick(sky, NEXT)
    listed = neighbour.sources[neighbour.sources["type"] == "EXP"]
    assert len(listed) == 1
    with pytest.raises(ValueError, match="another brick"):
        measure_source(neighbour, int(listed["objid"][0]), 1)


def test_neighbour_names_come_from_the_brick_table(tmp_path):
    rows = [
        ("0001p300", 0.0, 0.3, 29.9, 30.1),
        ("3598p300", 359.7, 360.0, 29.9, 30.1),  # across RA 0
        ("0004p300", 0.3, 0.6, 29.9, 30.1),
        ("0001p302", 0.0, 0.31, 30.1, 30.3),
        ("0004p302", 0.31, 0.62, 30.1, 30.3),  # touches at the corner
        ("0007p300", 0.6, 0.9, 29.9, 30.1),
        ("0001p305", 0.0, 0.31, 30.3, 30.5),
    ]
    table = write_brick_table(tmp_path / "survey-bricks.fits", rows)
    assert neighbour_names(table, "0001p300", margin=600) == [
        "0001p302", "0004p300", "0004p302", "3598p300",
    ]  # fmt: skip
    with pytest.raises(ValueError):
        neighbour_names(table, "9999p300", margin=600)

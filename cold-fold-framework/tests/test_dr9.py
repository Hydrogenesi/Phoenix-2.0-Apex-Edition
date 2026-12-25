"""Tests of the Legacy Surveys DR9 reader on made-up bricks (blocker B06).

The files are simulated but laid out like real DR9 files: compressed image in
HDU 1, TAN projection, nanomaggies. No survey pixels are used.
"""

import math

import numpy as np
import pytest

galsim = pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from astropy.io import fits  # noqa: E402

from cold_fold_signatures.dr9 import (  # noqa: E402
    BrickConfig,
    coadd_path,
    measure_source,
    read_brick,
    star_psf,
    tractor_path,
)
from cold_fold_signatures.shapes import ShapeStatus  # noqa: E402

NAME = "1126p222"
SIZE = 900
SCALE = 0.262
SIGMA = 0.004  # nanomaggies per pixel
PSF = galsim.Moffat(beta=3.0, fwhm=1.2).shear(g1=0.03, g2=0.02)
GALAXY = (450.3, 449.6)
STARS = [
    (120.2, 130.7), (300.4, 110.1), (610.6, 140.3), (780.1, 300.8),
    (150.9, 420.5), (770.3, 610.2), (200.5, 760.4), (480.7, 790.6),
]  # fmt: skip


def stamp_at(image, profile, x, y):
    """Add a profile at 0-indexed pixel (x, y), as Tractor's bx and by count."""
    profile.drawImage(
        image, center=galsim.PositionD(x + 1, y + 1), add_to_image=True, scale=SCALE
    )


def row(objid, x, y, kind, flux, primary=True):
    return (objid, x, y, kind, flux, SIGMA**-2 / 50, primary)


def header(kind):
    head = fits.Header()
    head["BRICK"] = NAME
    head["CTYPE1"], head["CTYPE2"] = "RA---TAN", "DEC--TAN"
    head["CD1_1"], head["CD1_2"] = -SCALE / 3600, 0.0
    head["CD2_1"], head["CD2_2"] = 0.0, SCALE / 3600
    head["IMTYPE"] = kind
    return head


def write_brick(root, *, q=0.6, extra=(), stars=STARS, bits=(), scale=None, kind="EXP"):
    """Write one brick: a galaxy, stars, extra sources and mask bits (x, y, bit)."""
    image = galsim.ImageD(SIZE, SIZE)
    galaxy = galsim.Exponential(half_light_radius=3.0, flux=300.0)
    galaxy = galaxy.shear(q=q, beta=30 * galsim.degrees)
    stamp_at(image, galsim.Convolve(galaxy, PSF), *GALAXY)
    rows = [row(0, *GALAXY, kind, 300.0)]
    for x, y in stars:
        stamp_at(image, PSF.withFlux(100.0), x, y)
        rows.append(row(len(rows), x, y, "PSF", 100.0))
    for x, y, flux in extra:
        stamp_at(image, PSF.withFlux(flux), x, y)
        rows.append(row(len(rows), x, y, "REX", flux))
    pixels = image.array + np.random.default_rng(1).normal(0, SIGMA, (SIZE, SIZE))
    mask = np.zeros((SIZE, SIZE), dtype=np.int16)
    for x, y, bit in bits:
        mask[y, x] |= 1 << bit

    planes = {
        "image-r": (pixels.astype("f4"), "RICE_1"),
        "invvar-r": (np.full((SIZE, SIZE), SIGMA**-2, "f4"), "RICE_1"),
        "psfsize-r": (np.full((SIZE, SIZE), 1.2, "f4"), "GZIP_1"),
        "maskbits": (mask, "HCOMPRESS_1"),
    }
    for product, (data, compression) in planes.items():
        path = coadd_path(root, NAME, product)
        path.parent.mkdir(parents=True, exist_ok=True)
        head = header(product.split("-")[0])
        if scale is not None:
            head["CD2_2"] = scale / 3600
        fits.HDUList(
            [
                fits.PrimaryHDU(),
                fits.CompImageHDU(data, head, compression_type=compression),
            ]
        ).writeto(path)
    columns = [
        ("objid", "i4"), ("bx", "f4"), ("by", "f4"), ("type", "S3"),
        ("flux_r", "f4"), ("flux_ivar_r", "f4"), ("brick_primary", "?"),
    ]  # fmt: skip
    path = tractor_path(root, NAME)
    path.parent.mkdir(parents=True, exist_ok=True)
    fits.BinTableHDU(np.array(rows, dtype=columns)).writeto(path)
    return pixels


@pytest.fixture(scope="module")
def clean(tmp_path_factory):
    root = tmp_path_factory.mktemp("south")
    pixels = write_brick(root)
    return root, pixels


def test_paths_match_the_dr9_layout(tmp_path):
    assert coadd_path(tmp_path, NAME, "image-r") == (
        tmp_path / "coadd/112/1126p222/legacysurvey-1126p222-image-r.fits.fz"
    )
    assert tractor_path(tmp_path, NAME) == (
        tmp_path / "tractor/112/tractor-1126p222.fits"
    )


@pytest.mark.parametrize("name", ["../../etc", "1126x222", "1126p22", ""])
def test_a_malformed_brick_name_raises(tmp_path, name):
    with pytest.raises(ValueError):
        coadd_path(tmp_path, name, "image-r")


def test_pixels_survive_compression(clean):
    root, pixels = clean
    brick = read_brick(root, NAME)
    assert np.abs(brick.image - pixels).max() < SIGMA
    assert brick.invvar == pytest.approx(SIGMA**-2, rel=1e-3)
    assert brick.maskbits.dtype.kind == "i"
    assert brick.psfsize == pytest.approx(1.2)


def test_an_unexpected_pixel_scale_raises(tmp_path):
    write_brick(tmp_path, scale=0.4)
    with pytest.raises(ValueError, match="scale"):
        read_brick(tmp_path, NAME)


def test_a_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_brick(tmp_path, NAME)


def test_the_psf_comes_from_stars_in_the_same_image(clean):
    brick = read_brick(clean[0], NAME)
    psf = star_psf(brick, *GALAXY)
    truth = PSF.drawImage(nx=63, ny=63, scale=SCALE)
    measured = galsim.hsm.FindAdaptiveMom(galsim.Image(psf))
    expected = galsim.hsm.FindAdaptiveMom(truth)
    assert psf.sum() == pytest.approx(1.0)
    assert measured.moments_sigma == pytest.approx(expected.moments_sigma, rel=0.02)
    assert measured.observed_e1 == pytest.approx(expected.observed_e1, abs=0.01)
    assert measured.observed_e2 == pytest.approx(expected.observed_e2, abs=0.01)


def test_five_good_stars_are_enough_for_a_psf(tmp_path):
    write_brick(tmp_path, stars=STARS[:5])
    assert star_psf(read_brick(tmp_path, NAME), *GALAXY) is not None


def test_a_flagged_star_is_not_used_for_the_psf(tmp_path):
    x, y = (round(v) for v in STARS[4])
    write_brick(tmp_path, stars=STARS[:5], bits=[(x + 5, y, 3)])
    assert star_psf(read_brick(tmp_path, NAME), *GALAXY) is None


def test_a_star_with_a_neighbour_is_not_used_for_the_psf(tmp_path):
    x, y = STARS[4]
    write_brick(tmp_path, stars=STARS[:5], extra=[(x + 12, y, 5.0)])
    assert star_psf(read_brick(tmp_path, NAME), *GALAXY) is None


def test_too_few_stars_is_its_own_exclusion(tmp_path):
    write_brick(tmp_path, stars=STARS[:3])
    brick = read_brick(tmp_path, NAME)
    assert star_psf(brick, *GALAXY) is None
    assert measure_source(brick, 0, 1).status is ShapeStatus.NO_PSF


def test_a_galaxy_is_measured_from_files(clean):
    result = measure_source(read_brick(clean[0], NAME), 0, 1)
    assert result.status is ShapeStatus.OK
    assert result.e == pytest.approx(math.sqrt(1 - 0.6**2), rel=0.03)
    # Circular r50 of this inclined disk is close to its half-light radius.
    assert result.r_e_arcsec == pytest.approx(3.0, rel=0.08)


@pytest.mark.parametrize("bit", [1, 3, 6, 10, 11, 13])
def test_a_flagged_pixel_on_the_galaxy_excludes_it(tmp_path, bit):
    write_brick(tmp_path, bits=[(460, 450, bit)])
    result = measure_source(read_brick(tmp_path, NAME), 0, 1)
    assert result.status is ShapeStatus.MASKED


@pytest.mark.parametrize("bit", [0, 2, 4, 5, 7, 8, 9, 12])
def test_other_flags_do_not_exclude(tmp_path, bit):
    # Brick edge, other bands, infrared, and the large-galaxy atlas flag,
    # which covers the target galaxy itself.
    write_brick(tmp_path, bits=[(460, 450, bit)])
    result = measure_source(read_brick(tmp_path, NAME), 0, 1)
    assert result.status is ShapeStatus.OK


def test_a_bright_neighbour_excludes_the_galaxy(tmp_path):
    write_brick(tmp_path, extra=[(475.0, 450.0, 60.0)])
    result = measure_source(read_brick(tmp_path, NAME), 0, 1)
    assert result.status is ShapeStatus.MASKED


def test_a_faint_neighbour_does_not(tmp_path):
    write_brick(tmp_path, extra=[(475.0, 450.0, 1.0)])
    result = measure_source(read_brick(tmp_path, NAME), 0, 1)
    assert result.status is ShapeStatus.OK


def test_the_stamp_grows_until_the_galaxy_fits(clean):
    brick = read_brick(clean[0], NAME)
    small_first = BrickConfig(stamp_half_sizes=(20, 150))
    only_small = BrickConfig(stamp_half_sizes=(20,))
    assert measure_source(brick, 0, 1, small_first).status is ShapeStatus.OK
    assert measure_source(brick, 0, 1, only_small).status is ShapeStatus.TRUNCATED


@pytest.mark.parametrize("objid", [999, 1])
def test_only_a_catalogued_galaxy_can_be_measured(clean, objid):
    with pytest.raises(ValueError):
        measure_source(read_brick(clean[0], NAME), objid, 1)

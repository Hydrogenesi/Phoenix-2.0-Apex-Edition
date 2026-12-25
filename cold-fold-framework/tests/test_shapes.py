"""Synthetic-galaxy tests for the raw-image shape pipeline (prereg A1, blocker B06).

Every image here is simulated with a known answer. No survey data are used.
"""

import math
from dataclasses import replace

import numpy as np
import pytest

galsim = pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from cold_fold_signatures.shapes import (  # noqa: E402
    ShapeConfig,
    ShapeStatus,
    growth_curve,
    light_radii,
    measure_shape,
    petrosian_radius,
)
from cold_fold_signatures.statistics import derive_seed  # noqa: E402

SCALE = 0.262
PSF = galsim.Moffat(beta=3.0, fwhm=1.2)
SEED = derive_seed(20261203, "test-shape-error")


def draw(profile, size=301, psf=PSF):
    if psf is not None:
        profile = galsim.Convolve(profile, psf)
    return profile.drawImage(nx=size, ny=size, scale=SCALE).array.astype(float)


def psf_stamp(psf=PSF):
    return psf.drawImage(nx=63, ny=63, scale=SCALE).array.astype(float)


def disk(q=0.6, half_light_radius=4.0, angle=30.0, flux=1e4, n=1.0):
    galaxy = galsim.Sersic(n=n, half_light_radius=half_light_radius, flux=flux)
    return galaxy.shear(q=q, beta=angle * galsim.degrees)


def measure(image, *, mask=None, sigma=1e-3, psf=None, config=ShapeConfig()):
    if mask is None:
        mask = np.zeros(image.shape, dtype=bool)
    invvar = np.full(image.shape, sigma**-2)
    if psf is None:
        psf = psf_stamp()
    return measure_shape(image, invvar, mask, psf, SEED, config)


# --- Eccentricity ----------------------------------------------------------


@pytest.mark.parametrize("n", [1.0, 4.0])
@pytest.mark.parametrize("half_light_radius", [2.0, 4.0, 6.0])
@pytest.mark.parametrize("q", [0.9, 0.7, 0.4, 0.2])
def test_eccentricity_is_recovered_within_five_percent(n, half_light_radius, q):
    image = draw(disk(q=q, half_light_radius=half_light_radius, n=n))
    result = measure(image)
    assert result.status is ShapeStatus.OK
    assert result.e == pytest.approx(math.sqrt(1 - q * q), rel=0.05)
    assert result.e == pytest.approx(math.sqrt(1 - result.q**2))


def test_psf_correction_undoes_an_elongated_psf():
    psf = PSF.shear(g1=0.1, g2=0.0)
    image = draw(disk(q=0.7, half_light_radius=2.0, angle=90.0), psf=psf)
    corrected = measure(image, psf=psf_stamp(psf))
    assert corrected.q == pytest.approx(0.7, rel=0.03)


@pytest.mark.parametrize("angle", [10.0, 80.0, 135.0])
def test_position_angle_is_counterclockwise_from_the_x_axis(angle):
    result = measure(draw(disk(angle=angle)))
    assert result.position_angle_deg == pytest.approx(angle, abs=1.0)


@pytest.mark.parametrize("n", [1.0, 4.0])
@pytest.mark.parametrize("q", [0.9, 0.6, 0.3])
def test_reported_error_matches_the_scatter_over_noise_realizations(n, q):
    # GalSim's own corrected_shape_err fails this: 1.3 to 4.5 times too small.
    clean = draw(disk(q=q, half_light_radius=2.5, n=n), size=121)
    sigma = 0.5
    rng = np.random.default_rng(derive_seed(20261203, "test-shape-noise"))
    invvar = np.full(clean.shape, sigma**-2)
    mask = np.zeros(clean.shape, dtype=bool)
    results = [
        measure_shape(
            clean + rng.normal(0.0, sigma, clean.shape), invvar, mask, psf_stamp(), seed
        )
        for seed in range(80)
    ]
    measured = [r for r in results if r.status is ShapeStatus.OK]
    assert len(measured) >= 75
    scatter = np.std([r.e for r in measured], ddof=1)
    assert np.median([r.e_err for r in measured]) == pytest.approx(scatter, rel=0.3)


def test_the_noise_seed_changes_only_the_error():
    image = draw(disk())
    invvar = np.ones(image.shape)
    mask = np.zeros(image.shape, dtype=bool)
    first = measure_shape(image, invvar, mask, psf_stamp(), 1)
    second = measure_shape(image, invvar, mask, psf_stamp(), 2)
    assert first.e_err != second.e_err
    assert replace(first, e_err=None) == replace(second, e_err=None)


# --- Radii and concentration ----------------------------------------------


def test_growth_curve_of_a_uniform_image_is_the_circle_area():
    radii = np.array([5.0, 10.0, 20.0])
    flux = growth_curve(np.ones((61, 61)), (30.0, 30.0), radii)
    assert flux == pytest.approx(np.pi * radii**2, rel=0.005)


def exponential_light(x):
    """Fraction of an exponential disk's light inside x scale lengths."""
    return 1 - (1 + x) * math.exp(-x)


def solve(function, low, high):
    """Root of a function that is positive at low and negative at high."""
    for _ in range(80):
        middle = (low + high) / 2
        low, high = (middle, high) if function(middle) > 0 else (low, middle)
    return low


def exact_petrosian_radius():
    """r_P / h of an exponential disk, from its closed-form growth curve."""

    def excess(x):
        ring = exponential_light(1.25 * x) - exponential_light(0.8 * x)
        return ring / (1.25**2 - 0.8**2) / exponential_light(x) - 0.2

    return solve(excess, 1.0, 8.0)


def test_petrosian_radius_of_an_exponential_disk():
    scale_length = 4.0 / 1.67835
    image = draw(disk(q=1.0, half_light_radius=4.0), psf=None)
    radius = petrosian_radius(image, (150.0, 150.0), ShapeConfig()) * SCALE
    assert radius == pytest.approx(exact_petrosian_radius() * scale_length, rel=0.005)


def test_radii_of_an_exponential_disk_without_blur():
    total = exponential_light(2 * exact_petrosian_radius())
    r50 = solve(lambda x: 0.5 * total - exponential_light(x), 0.0, 9.0)
    r90 = solve(lambda x: 0.9 * total - exponential_light(x), 0.0, 9.0)
    image = draw(disk(q=1.0, half_light_radius=4.0), psf=None)
    result = measure(image, psf=psf_stamp(galsim.Gaussian(fwhm=0.6)))
    assert result.r_e_arcsec == pytest.approx(r50 * 4.0 / 1.67835, rel=0.005)
    assert result.c == pytest.approx(r90 / r50, rel=0.005)


@pytest.mark.parametrize("n", [1.0, 4.0])
@pytest.mark.parametrize("half_light_radius", [1.0, 2.0, 4.0])
@pytest.mark.parametrize("q", [0.8, 0.4])
def test_blur_is_removed_from_radius_and_concentration(n, half_light_radius, q):
    galaxy = disk(q=q, half_light_radius=half_light_radius, n=n)
    # Truth is drawn on pixels three times finer, which blur the core less.
    sharp = galsim.Convolve(galaxy, galsim.Gaussian(fwhm=0.2))
    fine = sharp.drawImage(nx=901, ny=901, scale=SCALE / 3, dtype=float).array
    r50, r90, _ = light_radii(fine, (450.0, 450.0), ShapeConfig())
    result = measure(draw(galaxy))
    assert result.r_e_arcsec == pytest.approx(r50 * SCALE / 3, rel=0.05)
    assert result.c == pytest.approx(r90 / r50, rel=0.05)


def test_radius_does_not_depend_on_the_seeing():
    galaxy = disk(half_light_radius=2.0)
    radii = []
    for fwhm in (0.9, 1.2, 1.6):
        psf = galsim.Moffat(beta=3.0, fwhm=fwhm)
        radii.append(measure(draw(galaxy, psf=psf), psf=psf_stamp(psf)).r_e_arcsec)
    assert max(radii) / min(radii) < 1.02


def test_de_vaucouleurs_is_more_concentrated_than_a_disk():
    spheroid = measure(draw(disk(n=4.0)))
    exponential = measure(draw(disk(n=1.0)))
    assert spheroid.c > exponential.c + 0.5


def test_flux_scale_does_not_change_the_result():
    faint = measure(draw(disk(flux=1e3)), sigma=1e-3)
    bright = measure(draw(disk(flux=1e5)), sigma=1e-1)
    assert bright.e == pytest.approx(faint.e, rel=1e-3)
    assert bright.r_e_arcsec == pytest.approx(faint.r_e_arcsec, rel=1e-3)
    assert bright.c == pytest.approx(faint.c, rel=1e-3)


# --- Exclusions ------------------------------------------------------------


def assert_excluded(result, status):
    assert result.status is status
    assert result.e is None
    assert result.e_err is None
    assert result.r_e_arcsec is None
    assert result.c is None


def test_an_unresolved_galaxy_is_excluded():
    result = measure(draw(disk(half_light_radius=0.2, q=0.8), size=101))
    assert_excluded(result, ShapeStatus.UNRESOLVED)


def test_a_flagged_pixel_on_the_galaxy_excludes_it():
    image = draw(disk())
    mask = np.zeros(image.shape, dtype=bool)
    mask[150, 160] = True
    assert_excluded(measure(image, mask=mask), ShapeStatus.MASKED)


def test_a_flagged_pixel_outside_the_aperture_does_not_exclude():
    image = draw(disk(half_light_radius=2.0))
    mask = np.zeros(image.shape, dtype=bool)
    mask[2, 2] = True
    assert measure(image, mask=mask).status is ShapeStatus.OK


def test_a_zero_weight_pixel_on_the_galaxy_excludes_it():
    image = draw(disk())
    invvar = np.ones(image.shape)
    invvar[150, 160] = 0.0
    result = measure_shape(image, invvar, np.zeros(image.shape, bool), psf_stamp(), SEED)
    assert_excluded(result, ShapeStatus.MASKED)


def test_a_galaxy_too_large_for_its_stamp_is_excluded():
    result = measure(draw(disk(half_light_radius=6.0), size=81))
    assert_excluded(result, ShapeStatus.TRUNCATED)


def test_an_empty_image_is_excluded():
    assert_excluded(measure(np.zeros((101, 101))), ShapeStatus.NO_MOMENTS)


def test_pure_noise_never_returns_nan():
    rng = np.random.default_rng(derive_seed(20261203, "test-pure-noise"))
    for _ in range(20):
        result = measure(rng.normal(size=(101, 101)), sigma=1.0)
        for value in (result.e, result.e_err, result.r_e_arcsec, result.c):
            assert value is None or math.isfinite(value)


# --- Reproducibility and inputs -------------------------------------------


def test_same_input_gives_bit_identical_output():
    image = draw(disk())
    assert measure(image) == measure(image.copy())


def test_inputs_are_not_modified():
    image = draw(disk())
    before = image.copy()
    measure(image)
    assert np.array_equal(image, before)


@pytest.mark.parametrize("bad", ["shape", "nan", "ndim", "negative_invvar"])
def test_malformed_input_raises(bad):
    image = np.ones((51, 51))
    invvar = np.ones((51, 51))
    mask = np.zeros((51, 51), dtype=bool)
    if bad == "shape":
        mask = mask[:-1]
    elif bad == "nan":
        image[0, 0] = np.nan
    elif bad == "ndim":
        image = image.ravel()
    else:
        invvar[0, 0] = -1.0
    with pytest.raises(ValueError):
        measure_shape(image, invvar, mask, psf_stamp(), SEED)

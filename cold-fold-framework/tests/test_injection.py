"""Tests of mock-galaxy injection (prereg A1, blocker B06). No survey pixels are used."""

import math

import numpy as np
import pytest
from scipy import ndimage

galsim = pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from cold_fold_signatures.dr9 import measure_source, star_psf  # noqa: E402
from cold_fold_signatures.injection import (  # noqa: E402
    MockGalaxy,
    Recovery,
    inject,
    random_position,
    recover,
    recovery_bias,
    true_shape,
)
from cold_fold_signatures.shapes import ShapeResult, ShapeStatus  # noqa: E402
from scripts.injection_recovery import made_up_brick  # noqa: E402

SPOT = (450.3, 440.8)


def mock(q=0.6, half_light_radius=3.0, flux=300.0, scale=0.1, size=501):
    profile = galsim.Exponential(half_light_radius=half_light_radius)
    profile = profile.shear(q=q, beta=30 * galsim.degrees)
    pixels = profile.drawImage(nx=size, ny=size, scale=scale, method="no_pixel").array
    return MockGalaxy(pixels.astype(float), scale, flux)


@pytest.fixture(scope="module")
def brick():
    return made_up_brick(seed=1)


def test_injection_adds_the_requested_light(brick):
    injected, _ = inject(brick, mock(flux=300.0), *SPOT)
    assert (injected.image - brick.image).sum() == pytest.approx(300.0, rel=0.02)


def test_injection_puts_the_light_at_the_requested_place(brick):
    added = inject(brick, mock(), *SPOT)[0].image - brick.image
    y, x = np.indices(added.shape)
    assert (x * added).sum() / added.sum() == pytest.approx(SPOT[0], abs=0.1)
    assert (y * added).sum() / added.sum() == pytest.approx(SPOT[1], abs=0.1)


def test_injected_light_is_blurred_once_by_the_image_psf(brick):
    # A mock much smaller than the PSF must come out looking like the PSF.
    point = mock(q=1.0, half_light_radius=0.05, scale=0.02, size=101)
    x, y = 450, 440
    added = inject(brick, point, x, y)[0].image - brick.image
    window = added[y - 31 : y + 32, x - 31 : x + 32]
    got = galsim.hsm.FindAdaptiveMom(galsim.Image(window.copy()))
    want = galsim.hsm.FindAdaptiveMom(galsim.Image(star_psf(brick, x, y)))
    assert got.moments_sigma == pytest.approx(want.moments_sigma, rel=0.01)


def test_injection_leaves_the_original_brick_alone(brick):
    before = brick.image.copy()
    count = len(brick.sources)
    injected, objid = inject(brick, mock(), *SPOT)
    assert np.array_equal(brick.image, before)
    assert len(brick.sources) == count
    assert len(injected.sources) == count + 1
    assert objid not in brick.sources["objid"]


def test_an_injected_galaxy_goes_through_the_survey_measurement(brick):
    injected, objid = inject(brick, mock(q=0.6), *SPOT)
    result = measure_source(injected, objid, 1)
    assert result.status is ShapeStatus.OK
    assert result.e == pytest.approx(0.8, rel=0.03)


def test_true_shape_of_a_known_disk():
    truth = true_shape(mock(q=0.6, half_light_radius=3.0))
    assert truth.e == pytest.approx(0.8, rel=0.01)
    wide = true_shape(mock(q=0.6, half_light_radius=6.0, scale=0.2))
    assert wide.r_e_arcsec == pytest.approx(2 * truth.r_e_arcsec, rel=0.01)
    assert wide.c == pytest.approx(truth.c, rel=0.01)


@pytest.mark.parametrize("n", [1.0, 2.5, 4.0])
@pytest.mark.parametrize("q", [0.3, 0.6, 0.95])
def test_true_ellipticity_is_not_set_by_a_softened_core(n, q):
    # Simulations soften the centre, which makes a sharp core look round.
    profile = galsim.Sersic(n=n, half_light_radius=1.5)
    profile = profile.shear(q=q, beta=30 * galsim.degrees)
    fine = profile.drawImage(nx=1201, ny=1201, scale=0.05, method="no_pixel").array
    pixels = ndimage.gaussian_filter(fine.astype(float), 1.7)[::2, ::2]
    truth = true_shape(MockGalaxy(pixels, 0.1, 1.0))
    assert truth.e == pytest.approx(math.sqrt(1 - q**2), abs=0.02)


def test_recover_agrees_with_the_truth_for_a_bright_galaxy(brick):
    recovery = recover(brick, mock(flux=1000.0), *SPOT, 1)
    assert recovery.measured.status is ShapeStatus.OK
    assert recovery.measured.e == pytest.approx(recovery.truth.e, rel=0.03)
    assert recovery.measured.r_e_arcsec == pytest.approx(
        recovery.truth.r_e_arcsec, rel=0.03
    )
    assert recovery.measured.c == pytest.approx(recovery.truth.c, rel=0.03)


def test_signal_to_noise_is_light_over_noise_in_the_aperture(brick):
    faint = recover(brick, mock(flux=100.0), *SPOT, 1).measured
    bright = recover(brick, mock(flux=1000.0), *SPOT, 1).measured
    # Expected for the bright one: light / (sigma * sqrt(pixels in aperture)).
    sigma = brick.invvar[0, 0] ** -0.5
    assert 0 < bright.snr < 1000.0 / sigma
    assert bright.snr / faint.snr == pytest.approx(10.0, rel=0.15)


def test_random_positions_repeat_from_the_seed_and_stay_inside(brick):
    first = [random_position(brick, seed) for seed in range(50)]
    assert first == [random_position(brick, seed) for seed in range(50)]
    assert len(set(first)) == 50
    height, width = brick.image.shape
    assert all(0 <= x <= width - 1 and 0 <= y <= height - 1 for x, y in first)


def test_random_positions_avoid_the_border_of_an_extended_brick(brick):
    height, width = brick.image.shape
    spots = [random_position(brick, seed, margin=300) for seed in range(50)]
    assert all(300 <= x <= width - 301 and 300 <= y <= height - 301 for x, y in spots)


@pytest.mark.parametrize("bad", ["flux", "scale", "nan", "empty", "outside"])
def test_malformed_mocks_raise(brick, bad):
    galaxy, spot = mock(), SPOT
    if bad == "flux":
        galaxy = MockGalaxy(galaxy.image, 0.1, 0.0)
    elif bad == "scale":
        galaxy = MockGalaxy(galaxy.image, -0.1, 1.0)
    elif bad == "nan":
        galaxy = MockGalaxy(np.full((51, 51), math.nan), 0.1, 1.0)
    elif bad == "empty":
        galaxy = MockGalaxy(np.zeros((51, 51)), 0.1, 1.0)
    else:
        spot = (-5.0, 10.0)
    with pytest.raises(ValueError):
        inject(brick, galaxy, *spot)


# --- The registered 5% rule -------------------------------------------------


def outcome(e, r_e, c, status=ShapeStatus.OK, snr=100.0):
    truth = ShapeResult(ShapeStatus.OK, e=0.5, r_e_arcsec=2.0, c=2.0)
    if status is not ShapeStatus.OK:
        return Recovery(truth, ShapeResult(status))
    return Recovery(truth, ShapeResult(status, e=e, r_e_arcsec=r_e, c=c, snr=snr))


def test_recovery_bias_is_the_median_fractional_error():
    outcomes = [outcome(0.50, 2.0, 2.2), outcome(0.51, 2.0, 2.2), outcome(0.9, 2.2, 2.2)]
    summary = recovery_bias(outcomes)
    assert summary["e"].median_bias == pytest.approx(0.02)
    assert summary["r_e_arcsec"].median_bias == pytest.approx(0.0)
    assert summary["c"].median_bias == pytest.approx(0.1)
    assert summary["e"].within_limit
    assert not summary["c"].within_limit


def test_recovery_bias_ignores_excluded_galaxies_but_counts_them():
    outcomes = [outcome(0.5, 2.0, 2.0), outcome(0, 0, 0, ShapeStatus.MASKED)]
    summary = recovery_bias(outcomes)
    assert summary["e"].measured == 1
    assert summary["e"].injected == 2


def test_a_minimum_snr_drops_faint_galaxies():
    outcomes = [outcome(0.5, 2.0, 2.0, snr=80.0), outcome(0.9, 2.0, 2.0, snr=10.0)]
    assert recovery_bias(outcomes, min_snr=50.0)["e"].median_bias == pytest.approx(0.0)
    assert recovery_bias(outcomes, min_snr=50.0)["e"].measured == 1


def test_nothing_measured_does_not_pass():
    summary = recovery_bias([outcome(0, 0, 0, ShapeStatus.MASKED)])
    assert summary["e"].median_bias is None
    assert not summary["e"].within_limit

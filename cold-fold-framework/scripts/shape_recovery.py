"""Recovery of e, R_e and c by the shape pipeline on simulated galaxies.

    python scripts/shape_recovery.py > recovery.md

Truth for R_e and c is the same estimator on the same galaxy without noise and
with a small 0.2 arcsec blur, drawn on pixels three times finer; truth for e is sqrt(1 - q^2). These are smooth Sersic galaxies on blank
sky, not IllustrisTNG galaxies in DR9 images, so this is a first check and not
the injection-recovery test the prereg requires. No survey data are used.
"""

import math
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import galsim
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cold_fold_signatures.shapes import (  # noqa: E402
    ShapeConfig,
    ShapeStatus,
    light_radii,
    measure_shape,
)
from cold_fold_signatures.statistics import derive_seed  # noqa: E402

MASTER_SEED = 20261203
SIZE = 301
PSF = galsim.Moffat(beta=3.0, fwhm=1.2)
PROFILES = {"disk": 1.0, "spheroid": 4.0}
HALF_LIGHT_RADII = (1.0, 2.0, 3.0, 5.0)  # arcsec
AXIS_RATIOS = (0.95, 0.8, 0.5, 0.25)
SIGNAL_TO_NOISE = (200, 50)  # matched-filter, noise-limited
CONFIG = ShapeConfig(noise_realizations=0)  # e_err is not studied here


def recover(cell, realizations=20):
    """Return one row: median fractional bias of e, R_e, c and the exclusions."""
    profile, radius, q, snr = cell
    scale = CONFIG.pixel_scale
    galaxy = galsim.Sersic(n=PROFILES[profile], half_light_radius=radius)
    galaxy = galaxy.shear(q=q, beta=30 * galsim.degrees)

    def draw(thing, size=SIZE):
        return thing.drawImage(nx=size, ny=size, scale=scale).array.astype(float)

    psf = draw(PSF, 63)
    # The small blur keeps the spheroid core drawable in little memory.
    fine = 3 * SIZE
    sharp = galsim.Convolve(galaxy, galsim.Gaussian(fwhm=0.2))
    sharp = sharp.drawImage(nx=fine, ny=fine, scale=scale / 3, dtype=float).array
    r50, r90, _ = light_radii(sharp, (fine // 2, fine // 2), CONFIG)
    blurred = draw(galsim.Convolve(galaxy, PSF))
    mask = np.zeros(blurred.shape, dtype=bool)
    ones = np.ones(blurred.shape)

    sigma = math.sqrt(np.sum(blurred**2)) / snr
    rng = np.random.default_rng(derive_seed(MASTER_SEED, f"shape-recovery:{cell}"))
    results = [
        measure_shape(
            blurred + sigma * rng.standard_normal(blurred.shape),
            ones / sigma**2,
            mask,
            psf,
            0,
            CONFIG,
        )
        for _ in range(realizations)
    ]
    good = [r for r in results if r.status is ShapeStatus.OK]
    lost = Counter(r.status.value for r in results if r.status is not ShapeStatus.OK)

    def bias(name, true):
        if not good:
            return None
        return float(np.median([getattr(r, name) for r in good]) / true - 1)

    return (
        cell,
        bias("e", math.sqrt(1 - q * q)),
        bias("r_e_arcsec", r50 * scale / 3),
        bias("c", r90 / r50),
        dict(lost),
        realizations,
    )


def main():
    cells = list(product(PROFILES, HALF_LIGHT_RADII, AXIS_RATIOS, SIGNAL_TO_NOISE))
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(recover, cells))

    def show(value):
        if value is None:
            return "none"
        return f"{value:+.1%}" + (" **over 5%**" if abs(value) > 0.05 else "")

    print("| Profile | R_e (arcsec) | q | S/N | e bias | R_e bias | c bias | Excluded |")
    print("|---|---|---|---|---|---|---|---|")
    for (profile, radius, q, snr), e, r_e, c, lost, total in rows:
        excluded = ", ".join(f"{k} {v}/{total}" for k, v in lost.items()) or "0"
        print(
            f"| {profile} | {radius} | {q} | {snr} "
            f"| {show(e)} | {show(r_e)} | {show(c)} | {excluded} |"
        )


if __name__ == "__main__":
    main()

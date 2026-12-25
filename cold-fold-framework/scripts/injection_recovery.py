"""Injection recovery of e, R_e and c on a made-up brick.

    python scripts/injection_recovery.py > injection.md

Simulated Sersic galaxies are injected at random places in simulated DR9-like
images and measured by the survey code. This exercises the machinery of the
prereg's injection test. It is not that test, which needs IllustrisTNG
galaxies in real DR9 images. No survey data are used.
"""

import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import galsim
import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cold_fold_signatures.dr9 import Brick, BrickConfig  # noqa: E402
from cold_fold_signatures.injection import (  # noqa: E402
    MockGalaxy,
    random_position,
    recover,
    recovery_bias,
)
from cold_fold_signatures.shapes import ShapeConfig, ShapeStatus  # noqa: E402
from cold_fold_signatures.statistics import derive_seed  # noqa: E402

MASTER_SEED = 20261203
SCALE = 0.262
SIGMA = 0.004  # nanomaggies per pixel, about the DR9 r-band depth
INJECTIONS = 240
SNR_CUTS = (0, 25, 50, 100, 200)
CONFIG = BrickConfig(shape=ShapeConfig(noise_realizations=0))


def made_up_brick(seed, size=900, stars=24, galaxies=12):
    """Return a simulated brick with stars and faint galaxies on a jittered grid."""
    rng = np.random.default_rng(seed)
    psf = galsim.Moffat(beta=3.0, fwhm=1.2).shear(g1=0.03, g2=0.02)
    image = galsim.ImageD(size, size)
    count = stars + galaxies
    side = int(np.ceil(np.sqrt(count + 1)))
    cells = [
        (i, j) for i in range(side) for j in range(side) if (i, j) != (side // 2,) * 2
    ]
    rows = []
    for objid, cell in enumerate(rng.permutation(cells)[:count]):
        x, y = (cell + rng.uniform(0.35, 0.65, 2)) * size / side
        if objid < stars:
            kind, flux, profile = "PSF", rng.uniform(20, 100), psf
        else:
            kind, flux = "EXP", rng.uniform(2, 20)
            profile = galsim.Exponential(half_light_radius=rng.uniform(0.5, 1.5))
            profile = galsim.Convolve(profile, psf)
        centre = galsim.PositionD(x + 1, y + 1)
        profile.withFlux(flux).drawImage(
            image, center=centre, add_to_image=True, scale=SCALE
        )
        rows.append((objid, x, y, kind, flux, SIGMA**-2 / 50, True))
    columns = [
        ("objid", "i4"), ("bx", "f4"), ("by", "f4"), ("type", "U3"),
        ("flux_r", "f4"), ("flux_ivar_r", "f4"), ("brick_primary", "?"),
    ]  # fmt: skip
    return Brick(
        name="0000p000",
        image=image.array + rng.normal(0, SIGMA, (size, size)),
        invvar=np.full((size, size), SIGMA**-2),
        maskbits=np.zeros((size, size), dtype=np.int64),
        psfsize=np.full((size, size), 1.2),
        sources=np.array(rows, dtype=columns).view(np.recarray),
    )


def made_up_galaxy(seed):
    """Return a random smooth galaxy without blur or noise."""
    rng = np.random.default_rng(seed)
    radius = rng.uniform(1.0, 5.0)
    profile = galsim.Sersic(n=round(rng.uniform(0.8, 4.0), 1), half_light_radius=radius)
    profile = profile.shear(q=rng.uniform(0.2, 1.0), beta=rng.uniform(0, 180) * galsim.degrees)
    # The small blur stands in for the finite resolution of a simulated galaxy.
    fine = profile.drawImage(nx=1201, ny=1201, scale=0.05, method="no_pixel").array
    pixels = ndimage.gaussian_filter(fine, sigma=0.085 / 0.05)[::2, ::2]
    return MockGalaxy(pixels.astype(float), 0.1, float(np.exp(rng.uniform(1.0, 6.5))))


@lru_cache(maxsize=2)
def _brick(number):
    seed = derive_seed(MASTER_SEED, f"made-up-brick:{number}")
    return made_up_brick(seed, size=1500, stars=60, galaxies=30)


def _one(index):
    label = f"injection:{index}"
    brick = _brick(index * 8 // INJECTIONS)
    x, y = random_position(brick, derive_seed(MASTER_SEED, label + ":position"))
    galaxy = made_up_galaxy(derive_seed(MASTER_SEED, label + ":galaxy"))
    noise_seed = derive_seed(MASTER_SEED, label + ":noise")
    return recover(brick, galaxy, x, y, noise_seed, CONFIG)


def main():
    with ProcessPoolExecutor() as pool:
        outcomes = list(pool.map(_one, range(INJECTIONS), chunksize=10))

    print("| Minimum S/N | Measured | e bias | R_e bias | c bias |")
    print("|---|---|---|---|---|")
    for cut in SNR_CUTS:
        summary = recovery_bias(outcomes, min_snr=cut)
        cells = []
        for feature in summary.values():
            if feature.median_bias is None:
                cells.append("none")
                continue
            flag = "" if feature.within_limit else " **over 5%**"
            cells.append(
                f"{feature.median_bias:+.1%} (scatter {feature.scatter:.1%}){flag}"
            )
        measured = summary["e"].measured
        print(f"| {cut or 'none'} | {measured}/{len(outcomes)} | {' | '.join(cells)} |")

    print("\n| Not measured because | Galaxies |\n|---|---|")
    reasons = Counter(o.measured.status for o in outcomes)
    for status, count in reasons.most_common():
        if status is not ShapeStatus.OK:
            print(f"| {status.value} | {count} |")


if __name__ == "__main__":
    main()

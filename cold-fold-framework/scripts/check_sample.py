"""Why the simulations are not checked against real galaxies (amendment A16).

    python scripts/check_sample.py > check_sample.md

Compares mock spirals with "real" ones in the survey, and with "real" ones just
outside it (redshift 0.10 to 0.12). Every galaxy is made up. A wrong spread in
the mocks and a true signal look the same in both samples, so the second sample
cannot tell them apart, and correcting with it removes a true signal.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cold_fold_signatures.features import (
    MAX_REDSHIFT,
    MIN_LOG_STELLAR_MASS,
    MIN_REDSHIFT,
    halo_mass,
    summarize,
)
from cold_fold_signatures.mock_masses import mock_stellar_mass
from cold_fold_signatures.statistics import derive_seed
from scripts.halo_scatter import (
    MASTER_SEED,
    Population,
    features,
    halo_abundance,
    q_s_shift,
    table,
)

HALOS, REPEATS = 600_000, 16
SURVEY, CHECK = (MIN_REDSHIFT, MAX_REDSHIFT), (MAX_REDSHIFT, 0.12)
SPIRAL_MASSES, SPIRAL_SHARE = (10, 10.5, 11, 11.5, 12), (0.60, 0.55, 0.35, 0.15, 0.05)
# Spread of e, R_e and c in the mocks, relative to the real galaxies.
CASES = {
    "Correct spread": (1, 1, 1),
    "10% too much in c": (1, 1, 1.10),
    "7% too much in e, R_e and c": (1.07, 1.07, 1.07),
    "10% too little in e, R_e and c": (0.90, 0.90, 0.90),
}


def spirals(label, redshifts, spread=(1, 1, 1), signal=False):
    rng = np.random.default_rng(derive_seed(MASTER_SEED, f"check-sample/{label}"))
    grid = np.linspace(11.2, 15, 4501)
    steps = (halo_abundance(grid)[1:] + halo_abundance(grid)[:-1]).cumsum()
    halo = np.interp(rng.random(HALOS), np.append(0, steps / steps[-1]), grid)
    z = np.cbrt(rng.uniform(redshifts[0] ** 3, redshifts[1] ** 3, HALOS))
    mass = mock_stellar_mass(halo, z, rng.standard_normal(HALOS))
    share = np.interp(mass, SPIRAL_MASSES, SPIRAL_SHARE)
    kept = (mass >= MIN_LOG_STELLAR_MASS) & (rng.random(HALOS) < share)
    halo, z, mass = halo[kept], z[kept], mass[kept]
    inferred = halo_mass(mass, z)
    kept = np.isfinite(inferred)
    halo, z, mass, inferred = halo[kept], z[kept], mass[kept], inferred[kept]
    e = np.sqrt(1 - rng.uniform(0.35, 1, len(mass)) ** 2)
    galaxies = Population(
        log_mass=mass,
        redshift=z,
        true_halo=halo,
        inferred_halo=inferred,
        true_lambda=0.016 * 10 ** (0.2 * spread[1] * rng.standard_normal(len(mass))),
        e=e.mean() + spread[0] * (e - e.mean()),
        c=rng.normal(2.35, 0.3 * spread[2], len(mass)),
    )
    return summarize(features(galaxies, signal))


def repeat(number):
    """Return, for each case, Q_s in both samples and after a correction."""
    real = [
        spirals(f"real/{name}/{signal}/{number}", name, signal=signal)
        for name in (SURVEY, CHECK)
        for signal in (False, True)
    ]
    rows = []
    for case, spread in CASES.items():
        mocks = [
            spirals(f"{case}/{name}/{number}", name, spread) for name in (SURVEY, CHECK)
        ]
        q = [q_s_shift(mocks[i // 2], sample) for i, sample in enumerate(real)]
        rows.append([*q, q[1] / q[3]])
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        values = np.array(list(pool.map(repeat, range(REPEATS))))
    error = (values.std(axis=0, ddof=1) / np.sqrt(REPEATS)).max()
    print(f"Means of {REPEATS} repeats. The largest standard error is {error:.3f}.\n")
    table(
        ["Spread in the mocks", "Survey, no signal", "Survey, signal of 1.10",
         "Check sample, no signal", "Check sample, same signal", "Signal left after correcting"],
        [[case, *(f"{v:.3f}" for v in row)]
         for case, row in zip(CASES, values.mean(axis=0), strict=True)],
    )  # fmt: skip

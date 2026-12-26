"""Effect on Q_s of missing small halos and wrong brightness (amendment A14).

    python scripts/mass_floor.py > mass_floor.md

Every galaxy, the "survey" ones included, is made up: centrals only, r < 19, and a
made-up mass-to-light ratio. See halo_scatter.py for the other assumptions. The
mocks have the fault named and the survey does not.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cold_fold_signatures.features import (
    COSMOLOGY,
    HALO_MASS_RANGE,
    MAX_REDSHIFT,
    MIN_REDSHIFT,
    halo_mass,
    summarize,
)
from cold_fold_signatures.mock_masses import mock_stellar_mass
from cold_fold_signatures.mock_photometry import MAGNITUDE_LIMIT
from cold_fold_signatures.statistics import derive_seed
from scripts.halo_scatter import (
    MASTER_SEED,
    Population,
    features,
    halo_abundance,
    q_s_shift,
    table,
)

HALOS = 6_000_000
FLOORS = (9.0, 9.5, 10.0)
SOLAR_R = 4.65  # absolute r magnitude of the Sun
FAULTS = {
    "None": {},
    "No halos below 10^11.04": {"smallest": 11.04},
    "No halos below 10^11.5": {"smallest": 11.5},
    "No halos below 10^11.8": {"smallest": 11.8},
    "0.25 mag too faint": {"offset": 0.1},
    "0.25 mag too bright": {"offset": -0.1},
    "Mass-to-light trend +0.1 dex per dex": {"trend": 0.1},
    "Mass-to-light trend -0.1 dex per dex": {"trend": -0.1},
}


def population(fault, role):
    """Return, for each floor, summaries without and with a signal, and the count."""
    settings = FAULTS[fault]
    rng = np.random.default_rng(derive_seed(MASTER_SEED, f"mass-floor/{role}/{fault}"))
    grid = np.linspace(*HALO_MASS_RANGE, 4501)
    steps = (halo_abundance(grid)[1:] + halo_abundance(grid)[:-1]).cumsum()
    halo = np.interp(rng.random(HALOS), np.append(0, steps / steps[-1]), grid)
    halo = halo[halo > settings.get("smallest", 0)]
    z = np.cbrt(rng.uniform(MIN_REDSHIFT**3, MAX_REDSHIFT**3, len(halo)))
    mass = mock_stellar_mass(halo, z, rng.standard_normal(len(halo)))
    log_ratio = (
        np.interp(mass, [8, 9, 10, 11, 12], [-0.10, 0.02, 0.18, 0.32, 0.36])
        + settings.get("offset", 0)
        + settings.get("trend", 0) * (mass - 10)
        + 0.12 * rng.standard_normal(len(halo))
    )
    z_grid = np.linspace(MIN_REDSHIFT, MAX_REDSHIFT, 200)
    distance = np.interp(z, z_grid, COSMOLOGY.distmod(z_grid).value)
    r = SOLAR_R - 2.5 * (mass - log_ratio) + distance + z  # K-correction of about z
    kept = (r < MAGNITUDE_LIMIT) & (mass >= min(FLOORS))
    halo, z, mass = halo[kept], z[kept], mass[kept]
    inferred = halo_mass(mass, z)
    result = {}
    for floor in FLOORS:
        kept = (mass >= floor) & np.isfinite(inferred)
        count = int(kept.sum())
        galaxies = Population(
            log_mass=mass[kept],
            redshift=z[kept],
            true_halo=halo[kept],
            inferred_halo=inferred[kept],
            true_lambda=0.015 * 10 ** (0.2 * rng.standard_normal(count)),
            e=np.sqrt(1 - rng.uniform(0.2, 1, count) ** 2),
            c=rng.normal(2.6, 0.4, count),
        )
        pair = [summarize(features(galaxies, signal)) for signal in (False, True)]
        result[floor] = pair, count
    return result


if __name__ == "__main__":
    jobs = [(fault, "mocks") for fault in FAULTS] + [("None", "survey")]
    with ProcessPoolExecutor(max_workers=4) as pool:
        *mocks, survey = pool.map(population, *zip(*jobs, strict=True))
    print("Each cell: Q_s with no signal / with a real signal of 1.10.\n")
    rows = []
    for fault, mock in zip(FAULTS, mocks, strict=True):
        row = [fault]
        for floor in FLOORS:
            values = [q_s_shift(mock[floor][0][0], survey[floor][0][s]) for s in (0, 1)]
            row.append(" / ".join(f"{value:.3f}" for value in values))
        rows.append(row)
    table(["Fault in the mocks", *(f"Floor 10^{floor}" for floor in FLOORS)], rows)
    print("Survey galaxies kept: " + ", ".join(f"{survey[f][1]:,}" for f in FLOORS))

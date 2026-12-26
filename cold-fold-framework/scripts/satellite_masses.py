"""Effect on Q_s of how mock satellites get a halo mass (amendment A13).

    python scripts/satellite_masses.py > satellite_masses.md

Every galaxy, the "survey" ones included, is made up. See halo_scatter.py for the
assumptions. Satellites are added with a chosen share of the selected sample, as
a halo occupation model tuned to a survey would do.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cold_fold_signatures.features import (
    HALO_MASS_RANGE,
    MAX_REDSHIFT,
    MIN_REDSHIFT,
    halo_mass,
    summarize,
)
from cold_fold_signatures.mock_masses import mock_stellar_mass, subhalo_peak_mass
from cold_fold_signatures.statistics import derive_seed
from scripts.halo_scatter import (
    MASTER_SEED,
    SELECTIONS,
    Population,
    features,
    halo_abundance,
    q_s_shift,
    table,
)

GALAXIES = 1_000_000  # selected galaxies per population
BATCH = 1_000_000
# Survey satellite share: the mocks compared with it (rule, share, shift of centrals).
CASES = {
    0.45: [("own peak mass", 0.45, 0), ("own peak mass", 0.25, 0),
           ("like centrals", 0.45, 0), ("host mass", 0.45, 0)],
    0.25: [("own peak mass", 0.25, 0), ("own peak mass", 0.15, 0),
           ("own peak mass", 0.35, 0), ("own peak mass", 0.25, 0.05),
           ("host mass", 0.25, 0)],
}  # fmt: skip


def draw_halos(rng, weight):
    """Draw log halo masses with a weight per unit log mass."""
    grid = np.linspace(*HALO_MASS_RANGE, 4501)
    steps = (weight(grid)[1:] + weight(grid)[:-1]).cumsum()
    return np.interp(rng.random(BATCH), np.append(0, steps / steps[-1]), grid)


def satellite_hosts(log_halo):
    """Halo abundance times the published number of subhalos above the mass limit."""
    mu = 10 ** (HALO_MASS_RANGE[0] - log_halo)
    number = 10 ** (0.118 * log_halo) * (
        mu**-0.749 * np.exp(-((mu / 0.199) ** 1.088)) - np.exp(-((1 / 0.199) ** 1.088))
    )
    return halo_abundance(log_halo) * np.clip(number, 0, None)


def selected(rng, count, limit, draw_mass):
    """Return true mass, inferred mass, stellar mass and redshift of count galaxies."""
    parts, found = [], 0
    while found < count:
        halo = draw_mass()
        z = np.cbrt(rng.uniform(MIN_REDSHIFT**3, MAX_REDSHIFT**3, BATCH))
        mass = mock_stellar_mass(halo, z, rng.standard_normal(BATCH))
        kept = mass >= limit(z)
        halo, z, mass = halo[kept], z[kept], mass[kept]
        inferred = halo_mass(mass, z)
        kept = np.isfinite(inferred)
        parts.append(np.array([halo, inferred, mass, z])[:, kept])
        found += parts[-1].shape[1]
    return np.concatenate(parts, axis=1)[:, :count]


def population(rule, share, shift, selection, role):
    """Return summaries without and with a signal."""
    label = f"satellite-masses/{role}/{selection}/{rule}/{share}/{shift}"
    rng = np.random.default_rng(derive_seed(MASTER_SEED, label))

    def centrals(shift=shift):
        return draw_halos(rng, halo_abundance) + shift

    def satellites():
        if rule == "like centrals":
            return centrals(0)
        host = draw_halos(rng, satellite_hosts)
        return (
            host if rule == "host mass" else subhalo_peak_mass(host, rng.random(BATCH))
        )

    limit = SELECTIONS[selection]
    count = round(GALAXIES * share)
    halo, inferred, mass, z = np.concatenate(
        [
            selected(rng, GALAXIES - count, limit, centrals),
            selected(rng, count, limit, satellites),
        ],
        axis=1,
    )
    galaxies = Population(
        log_mass=mass,
        redshift=z,
        true_halo=halo,
        inferred_halo=inferred,
        true_lambda=0.015 * 10 ** (0.2 * rng.standard_normal(GALAXIES)),
        e=np.sqrt(1 - rng.uniform(0.2, 1, GALAXIES) ** 2),
        c=rng.normal(2.6, 0.4, GALAXIES),
    )
    return [summarize(features(galaxies, signal)) for signal in (False, True)]


if __name__ == "__main__":
    jobs = {
        (*case, s, "mocks")
        for cases in CASES.values()
        for case in cases
        for s in SELECTIONS
    }
    jobs |= {
        ("own peak mass", share, 0, s, "survey") for share in CASES for s in SELECTIONS
    }
    jobs = sorted(jobs)
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = dict(
            zip(jobs, pool.map(population, *zip(*jobs, strict=True)), strict=True)
        )
    for share, cases in CASES.items():
        print(f"## Survey with {share:.0%} satellites that follow A13\n")
        rows = []
        for rule, mock_share, shift in cases:
            row = [rule, f"{mock_share:.0%}", f"{shift:g}"]
            for signal in (0, 1):
                values = [
                    q_s_shift(
                        results[rule, mock_share, shift, s, "mocks"][0],
                        results["own peak mass", share, 0, s, "survey"][signal],
                    )
                    for s in SELECTIONS
                ]
                row.append(" / ".join(f"{value:.3f}" for value in values))
            rows.append(row)
        table(
            ["Satellite mass in the mocks", "Share", "Shift of centrals (dex)",
             "Q_s, no signal", "Q_s, signal of 1.10"],
            rows,
        )  # fmt: skip

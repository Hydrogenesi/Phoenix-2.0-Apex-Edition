"""Effect on Q_s of how spirals are selected in the mocks (amendment A15).

    python scripts/spiral_selection.py > spiral_selection.md

Every galaxy, the "survey" ones included, is made up. The differences between
spirals and other types, and the survey's spiral shares, are assumptions chosen
for this test, so the size of each effect is only a guide.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cold_fold_signatures.features import (
    HALO_MASS_RANGE,
    MAX_REDSHIFT,
    MIN_LOG_STELLAR_MASS,
    MIN_REDSHIFT,
    halo_mass,
    summarize,
)
from cold_fold_signatures.mock_masses import mock_stellar_mass
from cold_fold_signatures.spirals import count_spirals, fit_excess_removal
from cold_fold_signatures.statistics import derive_seed
from scripts.halo_scatter import (
    MASTER_SEED,
    Population,
    features,
    halo_abundance,
    q_s_shift,
    table,
)

HALOS = 3_000_000
REPEATS = 12
SHARE_MASSES = (10, 10.5, 11, 11.5, 12)
SURVEY = (0.60, 0.55, 0.35, 0.15, 0.05)  # made-up spiral share at those masses
TNG = (0.60, 0.60, 0.50, 0.45, 0.40)
TNG_LOW = (0.45, 0.50, 0.45, 0.40, 0.35)  # too few low-mass spirals

# (settings of the mocks, share of non-spirals wrongly labelled in the survey)
CASES = {
    "All galaxy types": ({"select": "all"}, 0),
    "TNG spirals, no removal": ({"select": "spirals"}, 0),
    "A15": ({}, 0),
    "A15, TNG with too few low-mass spirals": ({"share": TNG_LOW}, 0),
    "A15, 0.25 mag too faint": ({"dim": 0.1}, 0),
    "A15, 0.25 mag too bright": ({"dim": -0.1}, 0),
    "A15, spirals no brighter than others": ({"gap": 0}, 0),
    "A15, 10% wrong in both": ({"wrong": 0.10}, 0.10),
    "A15, 10% wrong in mocks, 5% in survey": ({"wrong": 0.10}, 0.05),
    "A15, 0% wrong in mocks, 5% in survey": ({}, 0.05),
    "A15, spirals vary 5% more in c": ({"spread": 1.05}, 0),
    "A15, spirals vary 10% more in c": ({"spread": 1.10}, 0),
}


def population(name, settings, survey_counts=None):
    """Return summaries without and with a signal, and the spiral counts."""
    rng = np.random.default_rng(derive_seed(MASTER_SEED, f"spiral-selection/{name}"))
    grid = np.linspace(*HALO_MASS_RANGE, 4501)
    steps = (halo_abundance(grid)[1:] + halo_abundance(grid)[:-1]).cumsum()
    halo = np.interp(rng.random(HALOS), np.append(0, steps / steps[-1]), grid)
    halo = halo[halo > 11.2]  # smaller halos do not reach the mass floor
    z = np.cbrt(rng.uniform(MIN_REDSHIFT**3, MAX_REDSHIFT**3, len(halo)))
    mass = mock_stellar_mass(halo, z, rng.standard_normal(len(halo)))
    kept = mass >= 9.6
    halo, z, mass = halo[kept], z[kept], mass[kept]
    n = len(mass)

    spiral = rng.random(n) < np.interp(mass, SHARE_MASSES, settings.get("share", TNG))
    # Spirals are brighter than other types of the same mass by gap dex.
    log_ratio = 0.18 + 0.14 * (mass - 10) + settings.get("dim", 0)
    log_ratio += settings.get("gap", 0.15) * np.where(spiral, -0.5, 0.5)
    magnitude = 4.65 - 2.5 * (mass - log_ratio - 0.10 * rng.standard_normal(n))

    labelled = spiral.copy()
    wrong = settings.get("wrong", 0)
    extra = int(spiral.sum() * wrong / (1 - wrong))
    labelled[rng.choice(np.flatnonzero(~spiral), extra, replace=False)] = True
    counts = count_spirals(magnitude, z, labelled)
    select = settings.get("select", "A15")
    if select == "all":
        chosen = np.ones(n, dtype=bool)
    elif select == "spirals":
        chosen = labelled
    else:
        removal = fit_excess_removal(survey_counts, {1: counts})
        chosen = removal.keep(magnitude, z, labelled, mock=1)

    q = np.where(
        spiral, np.sqrt(0.04 + 0.96 * rng.random(n) ** 2), rng.uniform(0.5, 1, n)
    )
    spread = 0.30 * settings.get("spread", 1)
    c = np.where(spiral, rng.normal(2.35, spread, n), rng.normal(3.05, 0.25, n))
    size = np.where(spiral, 0.016, 0.011) * 10 ** (0.2 * rng.standard_normal(n))
    inferred = halo_mass(mass, z)
    face_on = q > 0.35  # what the edge-on cutoff does
    chosen &= face_on & (mass >= MIN_LOG_STELLAR_MASS) & np.isfinite(inferred)
    columns = (mass, z, halo, inferred, size, np.sqrt(1 - q**2), c)
    galaxies = Population(*(column[chosen] for column in columns))
    return [summarize(features(galaxies, signal)) for signal in (False, True)], counts


def survey(wrong, repeat):
    settings = {"share": SURVEY, "wrong": wrong, "select": "spirals"}
    return population(f"survey/{wrong}/{repeat}", settings)


def shifts(repeat):
    """Return Q_s without and with a signal for every case."""
    surveys = {wrong: survey(wrong, repeat) for wrong in {w for _, w in CASES.values()}}
    rows = []
    for name, (settings, wrong) in CASES.items():
        summaries, counts = surveys[wrong]
        mock = population(f"{name}/{repeat}", settings, counts)[0][0]
        rows.append([q_s_shift(mock, summary) for summary in summaries])
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        values = np.array(list(pool.map(shifts, range(REPEATS))))
    mean = values.mean(axis=0)
    error = (values.std(axis=0, ddof=1) / np.sqrt(REPEATS)).max()
    print(f"Means of {REPEATS} repeats. The largest standard error is {error:.3f}.\n")
    rows = [
        [name, *(f"{v:.3f}" for v in row)]
        for name, row in zip(CASES, mean, strict=True)
    ]
    table(["Mocks use", "Q_s, no signal", "Q_s, signal of 1.10"], rows)

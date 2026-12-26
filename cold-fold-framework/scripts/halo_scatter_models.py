"""Q_s with the three registered scatter models of amendment A12, on made-up galaxies.

    python scripts/halo_scatter_models.py > halo_scatter_models.md

Every galaxy, the "survey" ones included, is made up. See halo_scatter.py for the
assumptions.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cold_fold_signatures.features import summarize
from cold_fold_signatures.mock_masses import SCATTER_MODELS, mass_scatter
from cold_fold_signatures.statistics import derive_seed
from scripts.halo_scatter import (
    MASTER_SEED,
    SELECTIONS,
    draw_population,
    features,
    q_s_shift,
    table,
)


def one(case):
    """Return summaries of one population without and with a signal."""
    role, selection, model = case
    seed = derive_seed(MASTER_SEED, f"halo-scatter-models/{role}/{selection}/{model}")
    scatter = partial(mass_scatter, model=model)
    population = draw_population(scatter, SELECTIONS[selection], seed, halos=8_000_000)
    return [summarize(features(population, signal)) for signal in (False, True)]


if __name__ == "__main__":
    cases = list(product(("mocks", "survey"), SELECTIONS, SCATTER_MODELS))
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = dict(zip(cases, pool.map(one, cases), strict=True))
    for selection in SELECTIONS:
        print(f"## Selection: {selection}\n")
        rows = []
        for mocks, survey in product(SCATTER_MODELS, repeat=2):
            reference = results["mocks", selection, mocks][0]
            null, signal = (
                q_s_shift(reference, sample)
                for sample in results["survey", selection, survey]
            )
            rows.append([mocks, survey, f"{null:.3f}", f"{signal:.3f}"])
        table(
            ["Mocks use", "Survey has", "Q_s, no signal", "Q_s, signal of 1.10"], rows
        )

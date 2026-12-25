"""Effect on Q_s of scatter in the stellar-to-halo mass relation (manifest gate G02).

    python scripts/halo_scatter.py > halo_scatter.md

The Q_s code gives each galaxy the halo mass at which the median relation equals
its stellar mass. Real galaxies scatter around that relation. This study draws
made-up galaxies with a known halo mass and asks how wrong the inferred halo
masses are, whether scatter that differs between the mocks and the survey fakes
a signal, and whether equal scatter hides a real one.

Every galaxy, the "survey" ones included, is made up. Galaxies are independent,
so large-scale structure is not included. This is not a run on real mocks.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cold_fold_signatures.features import (
    HALO_MASS_RANGE,
    MAX_REDSHIFT,
    MIN_REDSHIFT,
    SampleSummary,
    halo_mass,
    q_s_over_mocks,
    stellar_mass,
    summarize,
    virial_radius_kpc,
)
from cold_fold_signatures.statistics import derive_seed

MASTER_SEED = 20261203
SCATTERS = (0.0, 0.1, 0.2, 0.3)  # dex in stellar mass at fixed halo mass
SIZE_FOLLOWS = ("halo mass", "stellar mass")
SAMPLE_SIZES = (1000, 10000)
REFERENCES, CALIBRATIONS, SURVEYS = 300, 1000, 500
ALPHA = 0.01  # for illustration; the prereg sets the real threshold

# Lowest log10 stellar mass in the sample, at each redshift.
SELECTIONS = {
    "mass limit": lambda z: np.full_like(z, 10.0),
    "distance-dependent limit": lambda z: 9.5 + 2 * np.log10(z / MAX_REDSHIFT),
}
# Variance factor on lambda_spin, e and c that gives Q_s = 1.10 when log M,
# a quarter of the trace, is unchanged.
SIGNAL = (4 / 1.10 - 1) / 3


@dataclass(frozen=True)
class Population:
    log_mass: np.ndarray
    redshift: np.ndarray
    true_halo: np.ndarray
    inferred_halo: np.ndarray
    true_lambda: np.ndarray
    e: np.ndarray
    c: np.ndarray


def halo_abundance(log_halo):
    """Halos per unit log mass, up to a constant.

    A fit, good to 0.01 dex, to the Tinker et al. 2008 mass function for the
    virial mass at z = 0.06 in the AbacusSummit c000 cosmology.
    """
    return 10 ** (
        -0.883 * (log_halo - 13) - 10 ** (0.714 * (log_halo - 14.474)) / np.log(10)
    )


def draw_population(scatter, limit, seed, halos=12_000_000):
    """Draw made-up galaxies that pass the selection and have an inferred halo mass.

    scatter is in dex, or a function of true log halo mass and redshift.
    """
    rng = np.random.default_rng(seed)
    grid = np.linspace(*HALO_MASS_RANGE, 4501)
    steps = (halo_abundance(grid)[1:] + halo_abundance(grid)[:-1]).cumsum()
    halo = np.interp(rng.random(halos), np.append(0, steps / steps[-1]), grid)
    # Constant density in a nearby volume: the count grows as z^3.
    z = np.cbrt(rng.uniform(MIN_REDSHIFT**3, MAX_REDSHIFT**3, halos))
    width = scatter(halo, z) if callable(scatter) else scatter
    mass = stellar_mass(halo, z) + width * rng.normal(size=halos)
    kept = mass >= limit(z)
    halo, z, mass = halo[kept], z[kept], mass[kept]
    inferred = halo_mass(mass, z)
    kept = np.isfinite(inferred)
    halo, z, mass, inferred = halo[kept], z[kept], mass[kept], inferred[kept]
    count = len(mass)
    return Population(
        log_mass=mass,
        redshift=z,
        true_halo=halo,
        inferred_halo=inferred,
        # Kravtsov 2013: R_e is about 0.015 R_vir, with 0.2 dex of scatter.
        true_lambda=0.015 * 10 ** (0.2 * rng.normal(size=count)),
        e=np.sqrt(1 - rng.uniform(0.2, 1, count) ** 2),
        c=rng.normal(2.6, 0.4, count),
    )


def features(population, signal=False, size_follows="halo mass"):
    """Return the measured Q_s features, optionally with a tighter true structure."""
    p = population
    lam, e, c = p.true_lambda, p.e, p.c
    if signal:
        shrink = np.sqrt(SIGNAL)
        lam, e, c = (x.mean() + shrink * (x - x.mean()) for x in (lam, e, c))
    if size_follows == "halo mass":
        # R_e = lambda * R_vir(true), then divided by R_vir(inferred).
        true, inferred = (
            virial_radius_kpc(m, p.redshift) for m in (p.true_halo, p.inferred_halo)
        )
        lam = lam * true / inferred
    return np.column_stack([p.log_mass, lam, e, c])


def q_s_shift(mock: SampleSummary, survey: SampleSummary) -> float:
    """Return Q_s of one very large survey against one very large mock."""
    return q_s_over_mocks({1: mock, 5001: survey}).q_s[5001]


def draws(rows, count, size, rng):
    """Summarise count random samples of the rows."""
    return [summarize(rows[rng.integers(0, len(rows), size)]) for _ in range(count)]


def study(name):
    """Return the results for one selection."""
    populations = {
        s: draw_population(s, SELECTIONS[name], derive_seed(MASTER_SEED, f"halo-scatter/{name}/{s}"))
        for s in SCATTERS
    }  # fmt: skip
    bias = {}
    for scatter, p in populations.items():
        error = p.inferred_halo - p.true_halo
        for low, high in ((10.0, 10.5), (10.5, 11.0), (11.0, 11.3), (11.3, 12.0)):
            inside = (p.log_mass >= low) & (p.log_mass < high)
            if inside.sum() >= 100:
                low68, median, high68 = np.percentile(error[inside], [16, 50, 84])
                bias[scatter, low, high] = median, (high68 - low68) / 2

    shift, signal, rates = {}, {}, {}
    for follows in SIZE_FOLLOWS:
        rows = {s: features(p, size_follows=follows) for s, p in populations.items()}
        tight = {s: features(p, True, follows) for s, p in populations.items()}
        whole = {s: summarize(r) for s, r in rows.items()}
        narrow = {s: summarize(r) for s, r in tight.items()}
        for mock in SCATTERS:
            for survey in SCATTERS:
                shift[follows, mock, survey] = q_s_shift(whole[mock], whole[survey])
                signal[follows, mock, survey] = q_s_shift(whole[mock], narrow[survey])
        if follows != "halo mass":
            continue
        for size in SAMPLE_SIZES:
            rng = np.random.default_rng(
                derive_seed(MASTER_SEED, f"halo-draws/{name}/{size}")
            )
            surveys = {s: draws(r, SURVEYS, size, rng) for s, r in rows.items()}
            signals = {s: draws(r, SURVEYS, size, rng) for s, r in tight.items()}
            for mock in SCATTERS:
                mocks = draws(rows[mock], REFERENCES + CALIBRATIONS, size, rng)
                keys = [*range(1, REFERENCES + 1), *range(5001, 5001 + CALIBRATIONS)]
                result = q_s_over_mocks(dict(zip(keys, mocks, strict=True)))
                null = np.sort(list(result.q_s.values()))

                def rejected(samples, result=result, null=null):
                    q_s = [result.reference.q_s(sample) for sample in samples]
                    extreme = len(null) - np.searchsorted(null, q_s, side="left")
                    return np.mean((1 + extreme) / (1 + len(null)) < ALPHA)

                for survey in SCATTERS:
                    rates[size, mock, survey] = rejected(surveys[survey])
                rates[size, mock, "signal"] = rejected(signals[mock])
    counts = {s: len(p.log_mass) for s, p in populations.items()}
    return name, counts, bias, shift, signal, rates


def table(header, rows):
    print("| " + " | ".join(header) + " |\n|" + "---|" * len(header))
    for row in rows:
        print("| " + " | ".join(row) + " |")
    print()


def report(name, counts, bias, shift, signal, rates):
    print(f"## Selection: {name}\n")
    print(f"Made-up galaxies per scatter value: {min(counts.values()):,} or more.\n")
    print("Inferred minus true log halo mass: median ± half the central 68% range.\n")
    bins = sorted({key[1:] for key in bias})
    table(
        ["Scatter (dex)", *(f"log M* {a:g} to {b:g}" for a, b in bins)],
        [
            [f"{s:g}", *(f"{round(bias[s, *b][0], 2) + 0.0:+.2f} ± {bias[s, *b][1]:.2f}" if (s, *b) in bias else "-" for b in bins)]
            for s in SCATTERS
        ],
    )  # fmt: skip
    survey_columns = [f"survey {s:g}" for s in SCATTERS]
    for follows in SIZE_FOLLOWS:
        print(f"Q_s with no real signal, if galaxy size follows {follows}.\n")
        table(
            ["Scatter (dex)", *survey_columns],
            [[f"mocks {m:g}", *(f"{shift[follows, m, s]:.3f}" for s in SCATTERS)] for m in SCATTERS],
        )  # fmt: skip
    for size in SAMPLE_SIZES:
        print(
            f"False alarms at p < {ALPHA:g} with {size:,} galaxies, size following halo mass.\n"
        )
        table(
            ["Scatter (dex)", *survey_columns],
            [[f"mocks {m:g}", *(f"{rates[size, m, s]:.1%}" for s in SCATTERS)] for m in SCATTERS],
        )  # fmt: skip
    print(
        "Q_s with a real signal of 1.10. The detection rates are for equal scatter.\n"
    )
    table(
        ["Survey scatter (dex)", "Mocks with equal scatter", "Mocks with no scatter",
         *(f"Detected, {n:,} galaxies" for n in SAMPLE_SIZES)],
        [
            [f"{s:g}", f"{signal['halo mass', s, s]:.3f}", f"{signal['halo mass', 0.0, s]:.3f}",
             *(f"{rates[n, s, 'signal']:.0%}" for n in SAMPLE_SIZES)]
            for s in SCATTERS
        ],
    )  # fmt: skip


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(study, SELECTIONS))
    for result in results:
        report(*result)

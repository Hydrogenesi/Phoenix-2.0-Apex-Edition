"""Tests of amendment A16: Q_s with three galaxy simulations. Made-up data only."""

import itertools

import numpy as np
import pytest

pytest.importorskip("galsim", reason="needs requirements-shapes.txt")

from cold_fold_signatures.features import MIN_GALAXIES, summarize
from cold_fold_signatures.simulations import (
    SIMULATIONS,
    compare_simulations,
    positive_q_s_claim,
)

KEYS = (1, 2, 3, 5001, 5002, 5003)


def mocks(spread=1.0, seed=0, count=20_000, keys=KEYS):
    rng = np.random.default_rng(seed)
    return {key: summarize(spread * rng.standard_normal((count, 4))) for key in keys}


def simulations(**spreads):
    return {
        name: mocks(spreads.get(name, 1.0), seed)
        for seed, name in enumerate(SIMULATIONS)
    }


def test_every_simulation_is_compared_with_every_other_both_ways():
    result = compare_simulations(simulations())
    assert set(result.mean_q_s) == set(itertools.permutations(SIMULATIONS, 2))
    assert len(result.mean_q_s) == 6
    assert result.agree


def test_q_s_is_the_mocks_variance_over_the_stand_in_surveys():
    result = compare_simulations(simulations(EAGLE=1.2))
    assert result.mean_q_s["EAGLE", "TNG100-1"] == pytest.approx(1 / 1.44, rel=0.02)
    assert result.mean_q_s["TNG100-1", "EAGLE"] == pytest.approx(1.44, rel=0.02)
    assert result.mean_q_s["TNG100-1", "TNG50-1"] == pytest.approx(1, rel=0.02)


@pytest.mark.parametrize(
    "variance_ratio, agree", [(1.06, True), (1.14, False), (1 / 1.14, False)]
)
def test_the_simulations_must_agree_within_the_smallest_effect(variance_ratio, agree):
    spread = variance_ratio**0.5
    assert compare_simulations(simulations(**{"TNG50-1": spread})).agree is agree


def test_one_missing_simulation_is_refused():
    incomplete = simulations()
    del incomplete["EAGLE"]
    with pytest.raises(ValueError, match="EAGLE"):
        compare_simulations(incomplete)


@pytest.mark.parametrize("key", ["survey", "ph020/cone1", 10001])
def test_survey_and_held_out_data_are_refused(key):
    samples = simulations()
    samples["EAGLE"][key] = samples["EAGLE"][1]
    with pytest.raises(ValueError):
        compare_simulations(samples)


def test_a_simulation_without_enough_galaxies_is_refused():
    samples = simulations()
    samples["TNG50-1"] = mocks(count=MIN_GALAXIES - 1)
    with pytest.raises(ValueError):
        compare_simulations(samples)


# ---------------------------------------------------------------- claim


def outcomes():
    return {(s, m): True for s in SIMULATIONS for m in ("main", "low", "high")}


def test_a_claim_needs_all_three_simulations_with_both_scatter_models():
    agreement = compare_simulations(simulations())
    assert positive_q_s_claim(outcomes(), agreement)
    for simulation, model in itertools.product(SIMULATIONS, ("main", "low")):
        assert not positive_q_s_claim(
            outcomes() | {(simulation, model): False}, agreement
        )


def test_the_high_scatter_model_is_reported_but_does_not_decide():
    agreement = compare_simulations(simulations())
    assert positive_q_s_claim(outcomes() | {("EAGLE", "high"): False}, agreement)


def test_no_claim_when_the_simulations_disagree():
    disagreement = compare_simulations(simulations(EAGLE=1.2))
    assert not positive_q_s_claim(outcomes(), disagreement)


def test_a_missing_outcome_is_an_error_not_a_pass():
    passed = outcomes()
    del passed["TNG50-1", "low"]
    with pytest.raises(ValueError, match="missing"):
        positive_q_s_claim(passed, compare_simulations(simulations()))

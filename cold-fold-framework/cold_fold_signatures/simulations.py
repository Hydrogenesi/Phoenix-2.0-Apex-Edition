"""Test how much Q_s depends on the galaxy simulation (prereg amendment A16).

The Q_s mocks are built three times, with galaxy shapes from three simulations.
Before unblinding, Q_s is computed between the simulations. If they disagree by
more than the smallest effect, H3 is Not evaluable and Q_s is exploratory.

Real galaxies are never compared here: that comparison is Q_s itself.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Mapping
from dataclasses import dataclass

from .features import SampleSummary, q_s_over_mocks
from .mock_masses import SCATTER_MODELS, q_s_claim
from .statistics import CALIBRATION_MOCK_INDICES, FALLBACK_CALIBRATION_PHASES

SIMULATIONS = ("TNG100-1", "TNG50-1", "EAGLE")  # the first is the main one
SMALLEST_EFFECT = 1.10


@dataclass(frozen=True)
class Agreement:
    """Mean Q_s for each pair: the stand-in for the survey, then the mocks."""

    mean_q_s: dict[tuple[str, str], float]

    @property
    def agree(self) -> bool:
        return all(
            1 / SMALLEST_EFFECT <= q <= SMALLEST_EFFECT for q in self.mean_q_s.values()
        )


def compare_simulations(
    samples: Mapping[str, Mapping[int | str, SampleSummary]],
) -> Agreement:
    """Compute Q_s between every two simulations, in both directions.

    samples holds each simulation's mocks, keyed as for q_s_over_mocks. Calibration
    mocks of one simulation take the survey's place, and reference mocks of the
    other are the mocks.
    """
    if set(samples) != set(SIMULATIONS):
        raise ValueError(f"need the mocks of exactly {', '.join(SIMULATIONS)}")
    for mocks in samples.values():
        q_s_over_mocks(mocks)  # refuses the survey, held-out phases and unknown keys
    means = {}
    for stand_in, simulation in itertools.permutations(SIMULATIONS, 2):
        mixed = {k: v for k, v in samples[simulation].items() if not _is_calibration(k)}
        mixed |= {k: v for k, v in samples[stand_in].items() if _is_calibration(k)}
        values = q_s_over_mocks(mixed).q_s
        if not values:
            raise ValueError(f"{stand_in} has no usable calibration mocks")
        means[stand_in, simulation] = math.fsum(values.values()) / len(values)
    return Agreement(means)


def positive_q_s_claim(
    passed: Mapping[tuple[str, str], bool], agreement: Agreement
) -> bool:
    """Say if a positive Q_s result may be claimed.

    passed says, for each simulation and scatter model, if Q_s met every
    registered threshold.
    """
    missing = [
        pair
        for pair in itertools.product(SIMULATIONS, SCATTER_MODELS)
        if pair not in passed
    ]
    if missing:
        raise ValueError(f"every result is required; missing {missing}")
    each = [
        q_s_claim({model: passed[simulation, model] for model in SCATTER_MODELS})
        for simulation in SIMULATIONS
    ]
    return agreement.agree and all(each)


def _is_calibration(key):
    if isinstance(key, str):
        return key.split("/")[0] in FALLBACK_CALIBRATION_PHASES
    return key in CALIBRATION_MOCK_INDICES

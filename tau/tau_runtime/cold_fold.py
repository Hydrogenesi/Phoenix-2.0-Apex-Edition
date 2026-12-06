"""The Cold Fold as the root beneath TUA.

    Cold Fold (cold-fold-engine/)  ->  TUA  ->  TAU (◎ ▲ ∞ ◯)  ->  Operator Interface

The Cold Fold is not a TAU module. It is the source underneath the whole stack
(Conductor's decision 2026-12-06: "The Actual Universe would not be without
the cold fold"). In code that means one rule: INIT_CORE, the first command of
the ◎ Inner Torus, is refused until a Cold Fold run shows that the fold has
formed.

"The fold has formed" is read from the engine itself: plate 2 (StalledFold) is
the plate that sets ``folded``, so the fold has formed when the run's trace has
a COMPLETE StalledFold step. Nothing else from the engine is carried into TAU
state: how tension, band and echo would map to curvature, spin_rate and the
other core variables is not defined, so the runtime does not guess.

The engine is run unchanged. Its trace digest is kept, so a saved runtime can
prove which Cold Fold run it stands on.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping

FOLD_PLATE = "StalledFold"


def _engine():
    try:
        import cold_fold_engine
    except ImportError as exc:  # pragma: no cover - exercised only without the engine
        raise ImportError(
            "cold_fold_engine is not installed. From the repository root run: "
            "pip install -e cold-fold-engine") from exc
    return cold_fold_engine


@dataclass(frozen=True)
class ColdFoldRoot:
    """What TAU keeps from one Cold Fold run."""

    engine_version: str
    digest: str               # SHA-256 trace digest from the engine
    steps: int
    fold_formed: bool
    fold_step: int | None     # trace index of the first COMPLETE StalledFold step
    final_status: str         # status of the last trace record
    final_band: str           # e.g. HA-8
    sealed: bool

    @classmethod
    def from_trace(cls, trace: Any) -> "ColdFoldRoot":
        cf = _engine()
        fold_step = next((r.index for r in trace
                          if r.source.endswith(f":{FOLD_PLATE}") and r.status is cf.Status.COMPLETE), None)
        final = trace.final_state
        if final is None:
            raise ValueError("Cold Fold trace is empty")
        return cls(engine_version=cf.__version__, digest=trace.digest(), steps=len(trace),
                   fold_formed=fold_step is not None, fold_step=fold_step,
                   final_status=trace.records[-1].status.value, final_band=final.band_id,
                   sealed=final.sealed)

    @classmethod
    def run(cls, **engine_kwargs: Any) -> "ColdFoldRoot":
        """Run the plate pipeline (``CosmogenicEngine().run()``) and keep the result."""
        return cls.from_trace(_engine().CosmogenicEngine(**engine_kwargs).run())

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ColdFoldRoot":
        return cls(**dict(data))

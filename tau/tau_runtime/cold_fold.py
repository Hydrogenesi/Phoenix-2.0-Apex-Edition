"""The Cold Fold as the root beneath TUA.

    Cold Fold (cold-fold-engine/)  ->  TUA <-> TAU (◎ ▲ ∞ ◯)  ->  Operator Interface

TUA and TAU are the same and reversible (Conductor's decision 2026-12-07).

The Cold Fold is not a TAU module. It is the source underneath the whole stack
(Conductor's decision 2026-12-06: "The Actual Universe would not be without
the cold fold"). In code that means one rule: INIT_CORE, the first command of
the ◎ Inner Torus, is refused until a Cold Fold run shows that the fold has
formed.

"The fold has formed" is read from the engine itself: plate 2 (StalledFold) is
the plate that sets ``folded``, so the fold has formed when the run's trace has
a COMPLETE StalledFold step.

Tension is the vacuum, the secreting seal of Infinity's division, and it sets
◎ curvature (Conductor, 2026-12-06). INIT_CORE takes curvature from the
engine's tension at the step where the fold forms. Echo, the count the
vacuum dynamo makes from tension, sets ◎ spin_rate, once, taken after the
dynamo first spins: at the first COMPLETE VacuumDynamo (plate 4) step
(Conductor, 2026-12-07: "After dynamo spins"; "with the absolute dynamo
spinning in movement, secreting nuclei, the cold fold in our universe is
done. It goes to tau."). Band, the rung
on the HA-0..HA-8 ladder, is recorded at the fold step and handed over in
INIT_CORE's record, but it sets no core variable (Conductor, 2026-12-07).
Nothing else from the engine is carried into TAU state.

The engine is run unchanged. Its trace digest is kept, so a saved runtime can
prove which Cold Fold run it stands on.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Mapping

FOLD_SOURCE = "plate:2:StalledFold"   # the engine's plate 2, the plate that sets ``folded``
DYNAMO_SOURCE = "plate:4:VacuumDynamo"   # the engine's plate 4, which turns tension into echo
# Cold Fold output -> the ColdFoldRoot field that carries its hand-off value
HANDOFF_FIELDS = {
    "tension": "tension_at_fold",     # at the fold step
    "echo": "echo_after_dynamo",      # after the dynamo first spins (Conductor, 2026-12-07)
    "band": "band_at_fold",           # at the fold step
}
FOLD_OUTPUTS = tuple(HANDOFF_FIELDS)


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
    tension_at_fold: int | None   # engine tension at that step; sets ◎ curvature (Conductor, 2026-12-06)
    final_status: str         # status of the last trace record
    final_band: str           # e.g. HA-8
    sealed: bool
    # Added 2026-12-07 with defaults, after the original fields, so the earlier
    # constructor shape still works.
    echo_at_fold: int | None = None   # engine echo at the fold step: the starting value, before the
                                      # dynamo runs. Recorded only; not handed over (Conductor,
                                      # 2026-12-07: "After dynamo spins")
    band_at_fold: str | None = None   # engine band rung at the fold step, e.g. HA-2; recorded only,
                                      # sets no core variable (Conductor, 2026-12-07)
    dynamo_step: int | None = None        # trace index of the first COMPLETE VacuumDynamo step
    echo_after_dynamo: int | None = None  # engine echo at that step; sets ◎ spin_rate ("After dynamo
                                          # spins", Conductor, 2026-12-07)
    # True only for roots built from a real engine trace (``from_trace``, ``run``)
    # or re-proved by re-running the engine (``from_dict``). It is not a constructor
    # argument, so a root built by hand or copied with ``dataclasses.replace`` (even
    # from a genuine root) is not backed by a run, and the runtime will not open the
    # gate for it.
    backed_by_run: bool = field(default=False, init=False, compare=False, repr=False)

    @classmethod
    def from_trace(cls, trace: Any) -> "ColdFoldRoot":
        cf = _engine()
        if not isinstance(trace, cf.Trace):
            raise TypeError("expected a cold_fold_engine Trace")
        fold = next((r for r in trace
                     if r.source == FOLD_SOURCE and r.status is cf.Status.COMPLETE and r.state.folded), None)
        fold_step = fold.index if fold else None
        # The first time the dynamo spins after the fold has formed.
        dynamo = next((r for r in trace
                       if fold and r.index > fold.index and r.source == DYNAMO_SOURCE
                       and r.status is cf.Status.COMPLETE), None)
        final = trace.final_state
        if final is None:
            raise ValueError("Cold Fold trace is empty")
        return cls(engine_version=cf.__version__, digest=trace.digest(), steps=len(trace),
                   fold_formed=fold is not None, fold_step=fold_step,
                   tension_at_fold=fold.state.tension if fold else None,
                   echo_at_fold=fold.state.echo if fold else None,
                   dynamo_step=dynamo.index if dynamo else None,
                   echo_after_dynamo=dynamo.state.echo if dynamo else None,
                   band_at_fold=fold.state.band_id if fold else None,
                   final_status=trace.records[-1].status.value, final_band=final.band_id,
                   sealed=final.sealed)._backed()

    @classmethod
    def run(cls, **engine_kwargs: Any) -> "ColdFoldRoot":
        """Run the plate pipeline (``CosmogenicEngine().run()``) and keep the result."""
        return cls.from_trace(_engine().CosmogenicEngine(**engine_kwargs).run())

    def _backed(self) -> "ColdFoldRoot":
        object.__setattr__(self, "backed_by_run", True)
        return self

    def handoff_value(self, output: str) -> Any:
        """The value this run hands to TAU for one Cold Fold output (HANDOFF_FIELDS)."""
        return getattr(self, HANDOFF_FIELDS[output])

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("backed_by_run")
        return d

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ColdFoldRoot":
        """Rebuild a saved root and prove it by re-running the default pipeline.

        The engine is deterministic, so a genuine default run reproduces the
        same record and digest. A record that does not match is refused.
        """
        saved = dict(data)
        rerun = cls.run()
        fresh = rerun.to_dict()
        unknown = set(saved) - set(fresh)
        if unknown:
            raise ValueError(f"saved Cold Fold record has unknown fields {sorted(unknown)}")
        # Records saved before these fields existed (2026-12-07) lack them; every
        # field they do carry must still match the fresh run.
        for added in ("echo_at_fold", "band_at_fold", "dynamo_step", "echo_after_dynamo"):
            saved.setdefault(added, fresh[added])
        claimed = cls(**saved)
        if claimed != rerun:
            raise ValueError(f"saved Cold Fold run {claimed.digest[:12]} does not match a fresh "
                             f"run of the engine ({rerun.digest[:12]}); refusing to restore it")
        return rerun

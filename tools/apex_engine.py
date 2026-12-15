#!/usr/bin/env python3
"""Apex Engine activation tool (draft): FLQG₁ and FLQG₂ only.

``Phoenix/apex-engine/v2.1-cycles/cycle-invocation.md`` gives the commands

    ./tools/apex_engine.py --activate FLQG1
    ./tools/apex_engine.py --activate FLQG2

and their expected output, but the script was never added. This draft
implements those two stages and nothing else. The printed lines are copied
from cycle-invocation.md word for word; the tool computes no physics. It
records that a stage ran, what the document says it takes and gives, and the
energy label the document carries (E₀).

Stage order follows the document's troubleshooting section ("Verify previous
stage completed successfully"): FLQG₂ takes Q₁, so it runs only after FLQG₁.

The other stages (REPRODUCTION, RELATIVITY, TOR1-3, TOE) and the other
commands in cycle-invocation.md are not drafted; asking for them fails.

State is kept in a JSON file (``--state``, default ``.apex_engine_state.json``
in the current directory) so separate runs see what ran before.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

SOURCE = "Phoenix/apex-engine/v2.1-cycles/cycle-invocation.md"

# Text from cycle-invocation.md, Phase III, Stages 1 and 2 (Activation Command,
# expected output). Do not edit without editing the source document.
STAGES: dict[str, dict] = {
    "FLQG1": {
        "number": 1,
        "header": "[Stage 1/8] FLQG₁ — Substrate Quantum Geometry",
        "input": "∅ (void)",
        "output": "Q₁ (substrate quantum space)",
        "energy": "E₀",
        "transition": "⊕(∅) → Q₁",
        "requires": None,
        "validation": ["Substrate quantum space Q₁ created", "Energy balance: E(Q₁) = E₀"],
    },
    "FLQG2": {
        "number": 2,
        "header": "[Stage 2/8] FLQG₂ — Harmonic Quantum Structure",
        "input": "Q₁ (substrate space)",
        "output": "Q₂ (harmonic space)",
        "energy": "E₀",
        "transition": "⊗(Q₁) → Q₂",
        "requires": "FLQG1",
        "validation": ["Harmonic quantum space Q₂ created", "Energy balance: E(Q₂) = E₀",
                       "Resonance established"],
    },
}
NOT_DRAFTED = ("REPRODUCTION", "RELATIVITY", "TOR1", "TOR2", "TOR3", "TOE")

ACTIVE, ERROR = "ACTIVE", "ERROR"


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


class ApexEngine:
    """Holds which stages have been activated, in order."""

    def __init__(self, activated: list[dict] | None = None):
        self.activated: list[dict] = list(activated or [])

    # persistence ---------------------------------------------------------
    @classmethod
    def load(cls, path: Path) -> "ApexEngine":
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(data.get("activated", []))

    def save(self, path: Path) -> None:
        path.write_text(json.dumps({"source": SOURCE, "activated": self.activated},
                                   ensure_ascii=False, indent=2), encoding="utf-8")

    # stages --------------------------------------------------------------
    def is_active(self, stage: str) -> bool:
        return any(r["stage"] == stage for r in self.activated)

    def activate(self, stage: str, timestamp: str | None = None) -> dict:
        """Activate one stage. Returns a record with status ACTIVE or ERROR."""
        key = stage.upper()
        if key in NOT_DRAFTED:
            return {"stage": key, "status": ERROR,
                    "detail": f"{key} is listed in {SOURCE} but not drafted in this tool"}
        spec = STAGES.get(key)
        if spec is None:
            return {"stage": key, "status": ERROR, "detail": f"{stage} is not an Apex stage"}
        if self.is_active(key):
            return {"stage": key, "status": ERROR, "detail": f"{key} is already active"}
        need = spec["requires"]
        if need and not self.is_active(need):
            return {"stage": key, "status": ERROR,
                    "detail": f"{key} takes {spec['input']}; activate {need} first"}
        record = {"stage": key, "status": ACTIVE, "input": spec["input"], "output": spec["output"],
                  "energy": spec["energy"], "transition": spec["transition"],
                  "timestamp": timestamp or _now()}
        self.activated.append(record)
        return record

    def clear(self) -> None:
        self.activated = []


def render(record: dict) -> str:
    """The expected-output block from cycle-invocation.md for an ACTIVE record."""
    if record["status"] != ACTIVE:
        return f"[{record['stage']}] Status: {ERROR}\n{record['detail']}"
    spec = STAGES[record["stage"]]
    return "\n".join([spec["header"], f"Status: {ACTIVE}", f"Input: {spec['input']}",
                      f"Output: {spec['output']}", f"Energy: {spec['energy']}"])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Apex Engine activation (draft: FLQG1, FLQG2)")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--activate", metavar="STAGE", help="FLQG1 or FLQG2")
    g.add_argument("--status", action="store_true", help="list activated stages")
    g.add_argument("--clear-state", action="store_true", help="forget activated stages")
    p.add_argument("--state", type=Path, default=Path(".apex_engine_state.json"))
    a = p.parse_args(argv)

    engine = ApexEngine.load(a.state)
    if a.clear_state:
        engine.clear()
        engine.save(a.state)
        print("Apex Engine state cleared")
        return 0
    if a.status:
        if not engine.activated:
            print("No stages active")
        for r in engine.activated:
            print(render(r))
        return 0
    record = engine.activate(a.activate)
    print(render(record))
    if record["status"] != ACTIVE:
        return 1
    engine.save(a.state)
    return 0


if __name__ == "__main__":
    sys.exit(main())

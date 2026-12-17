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

The state is checked by ``validate_state`` when it is loaded, before a stage is
activated and before it is saved. Saving writes a temporary file in the same
folder, flushes and fsyncs it, then renames it over the target with
``os.replace``, so an interrupted save leaves the previous file whole.
Atomic replacement does not stop two runs that save at the same time from
overwriting each other's update. Decided (Conductor, 2026-12-16): one writer
at a time, no locking. The caller decides when to save; activating a stage
never saves by itself (the CLI saves after a successful --activate).

``ApexEngine.activate`` still refuses a stage that is already active, and the
CLI still exits 1 for it. Counting an already-active stage as success is done
by the Einstein Engine's dispatch (``tau_runtime.einstein``), not here.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import tempfile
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


RECORD_KEYS = ("stage", "status", "input", "output", "energy", "transition", "timestamp")
STATE_KEYS = ("source", "activated")


class StateError(ValueError):
    """Apex Engine state that is malformed or inconsistent."""


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def parse_timestamp(value, where: str = "timestamp") -> _dt.datetime:
    """An ISO 8601 timestamp with a UTC offset. Raises StateError otherwise."""
    if not isinstance(value, str):
        raise StateError(f"{where}: timestamp must be a string, got {type(value).__name__}")
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        when = _dt.datetime.fromisoformat(text)
    except ValueError:
        raise StateError(f"{where}: timestamp {value!r} is not ISO 8601") from None
    if when.tzinfo is None or when.utcoffset() is None:
        raise StateError(f"{where}: timestamp {value!r} has no timezone")
    return when


def validate_activated(records) -> list[dict]:
    """Check a list of activation records and return a copy of it.

    Each record must be an ACTIVE record for a known stage whose fields match
    ``STAGES``, no stage may appear twice, a stage's prerequisite must come
    before it, and timestamps must carry a timezone and never go backwards.
    """
    if not isinstance(records, list):
        raise StateError(f"activated must be a list, got {type(records).__name__}")
    out: list[dict] = []
    seen: set[str] = set()
    last: _dt.datetime | None = None
    for i, rec in enumerate(records):
        where = f"activated[{i}]"
        if not isinstance(rec, dict):
            raise StateError(f"{where}: must be an object, got {type(rec).__name__}")
        keys = set(rec)
        if keys != set(RECORD_KEYS):
            missing = sorted(set(RECORD_KEYS) - keys)
            extra = sorted(keys - set(RECORD_KEYS))
            raise StateError(f"{where}: missing keys {missing}, unexpected keys {extra}")
        stage = rec["stage"]
        spec = STAGES.get(stage) if isinstance(stage, str) else None
        if spec is None:
            raise StateError(f"{where}: {stage!r} is not an Apex stage {tuple(STAGES)}")
        if rec["status"] != ACTIVE:
            raise StateError(f"{where}: status must be {ACTIVE}, got {rec['status']!r}")
        for key in ("input", "output", "energy", "transition"):
            if rec[key] != spec[key]:
                raise StateError(f"{where}: {stage} {key} is {rec[key]!r}, expected {spec[key]!r}")
        if stage in seen:
            raise StateError(f"{where}: {stage} is activated twice")
        need = spec["requires"]
        if need and need not in seen:
            raise StateError(f"{where}: {stage} is recorded before {need}")
        when = parse_timestamp(rec["timestamp"], where)
        if last is not None and when < last:
            raise StateError(f"{where}: timestamp {rec['timestamp']} is earlier than the record before it")
        seen.add(stage)
        last = when
        out.append(dict(rec))
    return out


def validate_state(data) -> dict:
    """Check a whole state document and return a copy of it. Raises StateError."""
    if not isinstance(data, dict):
        raise StateError(f"state must be a JSON object, got {type(data).__name__}")
    extra = sorted(set(data) - set(STATE_KEYS))
    if extra:
        raise StateError(f"unexpected keys {extra}")
    if "activated" not in data:
        raise StateError("missing key 'activated'")
    source = data.get("source", SOURCE)
    if source != SOURCE:
        raise StateError(f"source is {source!r}, expected {SOURCE!r}")
    return {"source": SOURCE, "activated": validate_activated(data["activated"])}


def _fsync_dir(folder: Path) -> None:
    """Best effort: make the rename itself durable (POSIX only)."""
    if os.name != "posix":
        return
    try:
        fd = os.open(folder, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def atomic_write_text(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` so that a reader sees the old file or the new one, never half."""
    path = Path(path)
    folder = path.parent if str(path.parent) else Path(".")
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=f".{path.name}.", suffix=".tmp")
    try:
        try:
            fh = os.fdopen(fd, "w", encoding="utf-8")
        except BaseException:
            os.close(fd)
            raise
        with fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise
    _fsync_dir(folder)


class ApexEngine:
    """Holds which stages have been activated, in order."""

    def __init__(self, activated: list[dict] | None = None):
        self.activated: list[dict] = validate_activated([] if activated is None else activated)

    # persistence ---------------------------------------------------------
    @classmethod
    def load(cls, path: Path) -> "ApexEngine":
        """Read and check a state file. A missing file is an empty state."""
        path = Path(path)
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise StateError(f"not valid JSON ({e})") from None
        return cls(validate_state(data)["activated"])

    def state(self) -> dict:
        """The current state, checked. Raises StateError if it has been made invalid."""
        return validate_state({"source": SOURCE, "activated": self.activated})

    def save(self, path: Path) -> None:
        text = json.dumps(self.state(), ensure_ascii=False, indent=2) + "\n"
        atomic_write_text(Path(path), text)

    # stages --------------------------------------------------------------
    def is_active(self, stage: str) -> bool:
        return any(r["stage"] == stage for r in self.activated)

    def activate(self, stage: str, timestamp: str | None = None) -> dict:
        """Activate one stage. Returns a record with status ACTIVE or ERROR.

        Raises StateError if the engine's current state is invalid, so nothing
        is added on top of a corrupt state.
        """
        current = self.state()["activated"]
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
        stamp = _now() if timestamp is None else timestamp
        try:
            when = parse_timestamp(stamp)
            if current and when < parse_timestamp(current[-1]["timestamp"]):
                raise StateError(f"timestamp {stamp} is earlier than the last activation")
        except StateError as e:
            return {"stage": key, "status": ERROR, "detail": str(e)}
        record = {"stage": key, "status": ACTIVE, "input": spec["input"], "output": spec["output"],
                  "energy": spec["energy"], "transition": spec["transition"],
                  "timestamp": stamp}
        self.activated = current + [record]
        return dict(record)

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

    try:
        if a.clear_state:
            # Does not read the old file, so it also recovers from a corrupt one.
            ApexEngine().save(a.state)
            print("Apex Engine state cleared")
            return 0
        engine = ApexEngine.load(a.state)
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
    except StateError as e:
        print(f"apex_engine: invalid state in {a.state}: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"apex_engine: cannot use state file {a.state}: {e.strerror or e}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())

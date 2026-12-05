"""Save and load a TAU runtime (state, overrides, flow progress, history) as JSON.

Writes go to a temporary file in the same folder and are then renamed over the
target, so a crash mid-write never leaves a half-written file.
"""
from __future__ import annotations

import json
import os
import pathlib
import tempfile

from .dispatcher import TauRuntime


def save(runtime: TauRuntime, path: str | pathlib.Path) -> pathlib.Path:
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(runtime.snapshot(), fh, ensure_ascii=False, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return path


def load(path: str | pathlib.Path) -> TauRuntime:
    return TauRuntime.restore(json.loads(pathlib.Path(path).read_text(encoding="utf-8")))

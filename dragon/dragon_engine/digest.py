"""Deterministic fingerprint of a full Dragon Engine loop (degrees 0 to 71).

Floats are rounded to 12 significant digits before hashing, so the digest is
the same on Linux and Windows even if the C library's pow() differs in the
last bit.
"""

import hashlib
import json

from .ha_8_1_dragon import run


def _norm(value):
    if isinstance(value, float):
        return float(f"{value:.12g}")
    if isinstance(value, dict):
        return {k: _norm(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_norm(v) for v in value]
    return value


def trace(step=1):
    """Return run(deg) for every degree from 0 to 71 inclusive."""
    return [_norm(run(deg)) for deg in range(0, 72, step)]


def trace_digest():
    """SHA-256 of the full loop, as a hex string."""
    payload = json.dumps(trace(), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

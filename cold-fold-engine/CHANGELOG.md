# Changelog

## 7.1.0 — 2026-10
- Rebuilt the engine as an immutable, deterministic plate pipeline with three outcomes: COMPLETE, BLOCKED, and FAILED.
- Added `Runtime`, `DEFAULT_SCENARIO`, and a SHA-256 trace digest.
- Split the cycles into separate modules (`relativistic`, `collapse`, `demo`).
- Added a pytest suite, a CLI, and a PowerShell launcher.
- Added release tooling: `ci/golden.json` reference digests, `ci/verify_run.py`, a wheel-based release check, examples, and `tools/build_pyto.py` for the Pyto edition.
- Requires Python 3.10 or later.
- See docs/HISTORY.md for the defects fixed relative to the original prototype.

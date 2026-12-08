# cold_fold_engine

[![tests](https://github.com/Hydrogenesi/Phoenix-2.0-Apex-Edition/actions/workflows/cold-fold-engine.yml/badge.svg)](https://github.com/Hydrogenesi/Phoenix-2.0-Apex-Edition/actions/workflows/cold-fold-engine.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
<!-- After the first Zenodo release, add the DOI badge here -->

A deterministic, verifiable state machine for the Cold Fold framework, written in pure Python with no dependencies.

Every stage of the pipeline is a *plate*. A plate declares three things: **preconditions** (`check`), a **pure transition** (`apply`), and **postconditions** (`verify`). Running a plate ends in one of three outcomes: `COMPLETE`, `BLOCKED`, or `FAILED`. State is immutable, and every run produces a SHA-256 trace digest. You can therefore check reproducibility with a test instead of taking it on trust.

## Statement of need

Staged simulation and workflow scripts often report success unconditionally. When that happens, a "green" run cannot be told apart from a run in which nothing happened. `cold_fold_engine` is built on the rule that **a stage that cannot fail cannot inform**:

- It separates expected waiting (`BLOCKED`, where upstream has not delivered yet) from defects (`FAILED`, where a stage produced illegal state).
- It makes determinism checkable: replaying the same run gives the same digest.
- It keeps every transition pure, so runs can be replayed, compared, and audited.

**Who it is for:** researchers and developers who build staged or iterated computational models and want each stage's outcome to be explicit and the whole run to be reproducible bit for bit. It is also the computational core of the Cold Fold framework.

## Scope

This package contains **no physical model**. `tension`, `band`, and `echo` are dimensionless integer tokens that drive state transitions. They are not energy, temperature, or any other physical quantity. Nothing in the package integrates an equation of motion. The module names `relativistic` and `collapse` describe the *shape* of a state machine (a cyclic sweep and a geometric decay). They do not describe physical processes.

## Installation

Python 3.10 or later is required. There are no runtime dependencies.

```bash
git clone https://github.com/Hydrogenesi/Phoenix-2.0-Apex-Edition
cd Phoenix-2.0-Apex-Edition/cold-fold-engine
pip install -e ".[test]"        # pytest is needed only for the tests
python -m pytest tests -q       # expect: all tests pass
```

## Quick start

```bash
python runner.py organism                     # full plate pipeline; seals at HA-8
python runner.py runtime --max-steps 120      # stepped run with perturbations
python runner.py cycle --cycle collapse --tension 100 --verbose
```

```python
import cold_fold_engine as cf
trace = cf.Runtime(perturbations=cf.DEFAULT_SCENARIO).run(120)
print(len(trace), trace.digest())             # compare with ci/golden.json
```

On Windows: `.\coldfold.ps1`

On iPhone/iPad (Pyto): open `cold_fold_pyto.py` and tap Run. It bundles the whole package in one file and ends with a digest self-check.

Full API reference: [docs/API.md](docs/API.md).

## Examples and reference values

- `examples/01_quickstart.py` runs the full plate pipeline once.
- `examples/02_verify_reproducibility.py` replays the default runtime five times and checks it against the published digest.
- `ci/golden.json` is the single place the published reference digests are stored.
- `python -I ci/verify_run.py` checks that the installed package reproduces them.
- `ci/generate_manifest.py` records each built file's SHA-256 and size, and `ci/verify_manifest.py` checks the files against that record (exit 1 on any missing, changed, unlisted or badly named file).
- `ci/merge_gate.py` combines the checks' result files into one pass/fail.

Before each release, the `cold-fold release check` workflow builds the package, installs the wheel into a clean environment and runs the tests, the examples, the manifest check and the digest check against it. Each check writes a JSON result, and every job keeps its result files as a workflow artifact, even when a check fails. The merge gate fails the job if any check failed; it blocks a merge only once the job is a required status check on `main`.

## What a run does

The substrate is 127 nodes. 127 is a Mersenne prime (2⁷−1), so it has no
divisors but 1 and itself — every attempt to split it into `echo + 1` equal
groups leaves a residue. That residue is banked as `tension`, and the stall is
*computed*, not declared. You can check it by hand.

Each pass walks the nine plates in dependency order. Pass 1 stalls, folds,
and opens one echo band, then blocks: the crest gate needs echo band 3
(`canonicalThreshold` in the project configuration) and only band 2 is available.
Pass 2 banks a second residue, the dynamo trades it for another band, the gate
opens, and the run seals at HA-8 Apex.

```
pass 1  plate  0 Origin         ok    HA-0 -> HA-1
        plate  1 Division       ok    tension 0 -> 1, stalled
        plate  2 StalledFold    ok    HA-1 -> HA-2, folded
        plate  3 HingeBand      ok    HA-2 -> HA-3, echo 1 -> 2
        plate  4 VacuumDynamo   wait  insufficient tension: 1 < 2
        plate  5 CrestGenesis   wait  echo band 2 below canonical threshold 3
        ... 71, 72, 74          wait
pass 2  plate  1 Division       ok    tension 1 -> 2, stalled
        plate  4 VacuumDynamo   ok    tension 2 -> 0, echo 3 -> 4
        plate  5 CrestGenesis   ok    HA-4 -> HA-5
        plate 74 MasterPlate    ok    HA-7 -> HA-8, sealed
```

Five of nine plates blocking on pass 1 is the point. In the original code
every plate reported `COMPLETE` unconditionally, so this information did not
exist.

## Design

**Immutable state.** `EngineState` is a frozen dataclass; plates return new
states via `evolve()`. A plate cannot corrupt shared state, which is what
makes replay and the trace digest meaningful.

**Three real outcomes.** `COMPLETE` / `BLOCKED` / `FAILED`. `BLOCKED` means
"upstream did not deliver what I need" and leaves state untouched; `FAILED`
means "I ran and produced illegal state" and aborts the run.

**Determinism.** There is no randomness, no clock, and no I/O in any
transition. `Trace.digest()` is a SHA-256 over the trace's canonical JSON, so
"deterministic" is machine-checkable rather than asserted:

```python
>>> import cold_fold_engine as cf
>>> trace = cf.Runtime(perturbations=cf.DEFAULT_SCENARIO).run(120)
>>> trace.digest() == trace.digest()   # same run, same digest, every time
True
```

The published reference digests are in `ci/golden.json`.

**The governor.** `CosmogenicEngine` (plate 75) halts the run when banked
tension exceeds `TENSION_CAP` (64). This is the only place the engine stops
itself, and it stops on a computed condition. `DEFAULT_SCENARIO` deliberately
drives it past the cap at step 95 so the trip path is exercised.

## Layout

```
cold-fold-engine/
├── cold_fold_engine/
│   ├── state.py              EngineState, Status, StepRecord, Trace, constants
│   ├── plate.py              Plate contract: check / apply / verify
│   ├── origin.py             plate 0   OriginNucleus
│   ├── division.py           plate 1   DivisionAttempt
│   ├── stalled_fold.py       plate 2   StalledFold
│   ├── hinge_band.py         plate 3   HingeBand
│   ├── vacuum_dynamo.py      plate 4   VacuumDynamo
│   ├── crest_genesis.py      plate 5   CrestGenesis
│   ├── star_genesis.py       plate 71  StarGenesis
│   ├── galaxy_genesis.py     plate 72  GalaxyGenesis
│   ├── master_plate.py       plate 74  MasterPlate
│   ├── cosmogenic_engine.py  plate 75  orchestrator + governor
│   ├── runtime.py            Runtime, Perturbation, DEFAULT_SCENARIO
│   └── cycles/               one module per cycle
├── tests/                    pytest suite, incl. release-consistency checks
├── ci/                       golden.json (reference digests) + verify_run.py
├── examples/                 runnable examples
├── tools/build_pyto.py       regenerates cold_fold_pyto.py
├── cold_fold_pyto.py         single-file edition for Pyto (iPhone/iPad)
├── runner.py                 CLI
├── coldfold.ps1              PowerShell launcher
├── docs/                     API reference and development history
└── paper/                    JOSS paper
```

## Compatibility with the original call sites

| Original | Status |
|---|---|
| `ColdFoldV7(bus=None)` | works — alias for `CosmogenicEngine`; `bus` accepted and ignored |
| `plate.run_to_completion()` | works — but now returns real outcomes, not always `COMPLETE` |
| `result['final_state']`, `result['history']` | both keys present |
| `cf.Runtime(perturbations=cf.DEFAULT_SCENARIO)` | works |
| `rt.run(120)`, `len(tr)` | works — `len` ≤ budget, since a run may halt early |
| `from engine.cycles import relativistic, collapse, demo` | now `from cold_fold_engine.cycles import ...` |

## Extending it

Add a plate:

```python
from cold_fold_engine import Plate

class MyPlate(Plate):
    number, label = 42, "MyPlate"

    def check(self, state):
        return () if state.canonized else ("needs a canonical echo band",)

    def apply(self, state):                 # must be pure
        return state.evolve(band=state.band + 1)

    def verify(self, before, after):
        return () if after.band > before.band else ("no progress",)
```

Then insert it into `default_pipeline()` at the right dependency position.

Add a cycle: drop a module in `cycles/` subclassing `Cycle`, and add one entry
to `CYCLES` in `cycles/__init__.py`.


## Troubleshooting on Windows

- **`pyproject.toml` not found / `No module named 'cold_fold_engine'`.** The terminal is not in the engine folder. `cd` into the folder that contains `pyproject.toml` first; the prompt should end in `cold-fold-engine`. In Git Bash, quote paths that contain spaces: `cd "/c/Users/<you>/Downloads/My Folder/cold-fold-engine"`.
- **Can't find the folder.** In Git Bash: `find /c/Users/<you> -path "*cold-fold-engine/pyproject.toml" 2>/dev/null`.
- **`^[[200~` or a stray `~` appears in a pasted command.** That is terminal paste formatting. In Git Bash paste with Shift+Insert or right-click → Paste, and paste one line at a time.
- **Bash commands fail in PowerShell (or the reverse).** `.ps1` scripts such as `coldfold.ps1` run in PowerShell; `bash` scripts and `/c/...` paths are for Git Bash.
- **PowerShell won't run `coldfold.ps1`.** Allow scripts for the current window only: `Set-ExecutionPolicy -Scope Process Bypass`.
- **`python` opens the Microsoft Store or isn't found.** Use the launcher instead: `py -m pip install -e ".[test]"` and `py -m pytest tests -q`.
- **`pip` warns that a new release is available.** Harmless; it does not affect installation.

## Getting help and contributing

Maintainers: see [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) before cutting a release.

Bug reports, questions, and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md).

## Citation

If you use this software, please cite it. GitHub shows the citation details from [CITATION.cff](CITATION.cff) under "Cite this repository".

## License

MIT. See [LICENSE](LICENSE).

# TAU Engine runtime

The TAU and TUA architecture as machine-readable files, and a small runtime that
executes the 20 TAU commands against a state that those files describe.

```
Cold Fold (root, ../cold-fold-engine/)
   ↓
TUA (Identity Layer)  ⇄  TAU Engine (Execution Layer)  →  Operator Interface (Control Layer)
                         ◎ Inner Torus  8800  (core)
                         ▲ Apex Engine  7100  (apex_engine)
                         ∞ Outer Torus  8100  (geometry)
                         ◯ Shell Layer  8900  (shell)
```

![TAU architecture](docs/figures/tau_architecture_full.svg)

## Layout

| Folder | Contents |
|--------|----------|
| `schemas/` | `tau.schema.json` (TAU document: id, timestamp, Ω Σ Φ, lifecycle state, audit trail), `tau-architecture-v1.0.0.schema.json`, `tau-architecture-v1.1.0.schema.json`, `tau-state-v1.1.0.schema.json` (JSON Schema 2020-12), and `tau_schema.yaml` (layers, commands, command-to-variable map, diagnostics, overrides) |
| `contracts/` | `tau-interface.yaml`, the TAU Interface Contract (recon → maker → executor; Ω required, audit and checkpoint required) |
| `openapi/` | `tau-openapi-v1.1.0.yaml`, the TAU Runtime Interface (OpenAPI 3.1) |
| `docs/` | `TAU_UNIFIED_SCHEMA.md` (the specification), `OPEN_ISSUES.md`, `figures/` (SVG and PNG graphs) |
| `examples/` | the v1.0.0 instance as written and completed, five example states, and `tau-document.example.json` |
| `tau_runtime/` | the runtime package (a built wheel carries the schemas as `tau_runtime/schemas/`) |
| `tools/` | `validate_tau_state.py` (same command as before) and `render_architecture_svg.py` |
| `tests/` | schema and runtime tests |

## Install and test

Python 3.10 or later. Dependencies: `jsonschema`, `PyYAML`, and the Cold Fold engine from this repository.

```bash
cd tau
pip install -e ../cold-fold-engine -e ".[test]"
python -m pytest -q
```

## Validate a state

```bash
python -m tau_runtime examples/state-nominal.example.json             # VALID
python -m tau_runtime examples/state-violations.example.json          # C1 to C4
python tools/validate_tau_state.py STATE.json --context routing
```

Contexts: `nominal` (C1, C3, C4, C5), `routing` (C2, C3, C4, C5), `always` (C3, C4, C5), `all` (C1 to C5, the default).
Output is the same as the earlier `validate_tau_state.py`; `always` is the one addition, so the runtime can apply only the rules marked "always".

## Validate a TAU document

`schemas/tau.schema.json` describes one TAU document: `version`, `id` (UUID), `timestamp`,
`omega`, `sigma`, `phi`, a lifecycle `state` (initialized, validated, executing, persisted,
archived) and an optional `auditTrail`. Ω Σ Φ point to the agreed invariant objects in the
state schema (Conductor's decision 2026-12-06), so Σ and Φ keep their ranges.

```python
from tau_runtime import document_errors
document_errors(json.load(open("examples/tau-document.example.json")))   # []
```

`document_errors` also checks the `uuid` and `date-time` formats, which jsonschema skips by default.
The runtime does not yet produce these documents or move them through the lifecycle states;
how runtime commands map to those states is not defined.

## Lint and pre-commit

```bash
ruff check .                                   # config in pyproject.toml
python -m pytest -q --cov=tau_runtime          # coverage
pip install pre-commit && pre-commit install   # from the repository root; hooks run on tau/ only
```

## Run commands

```python
from tau_runtime import TauRuntime, TauState, save, load

from tau_runtime import ColdFoldRoot

root = ColdFoldRoot.run()            # run the Cold Fold plate pipeline; root.fold_formed is True
rt = TauRuntime(TauState.from_file("examples/state-nominal.example.json"), cold_fold=root)
rt.execute("INIT_CORE", {"curvature": 1.0, "core_integrity": 0.99})
rt.execute("LOAD_INVARIANTS", {"invariant_set": ["OMEGA", "SIGMA", "PHI"]})
rt.execute("CHECK_NUCLEUS")          # read only
rt.run_diagnostics()                 # Core, Apex, Harmonic, Shell Check
save(rt, "runs/tau.json")            # state, overrides, flow progress, history
rt = load("runs/tau.json")
```

Each call returns an `ExecuteCommandResponse`: `status` (`SUCCESS` or `FAILED`), `state_delta`, `diagnostics`.
`rt.handle({"command": ..., "payload": ..., "timestamp": ...})` takes an `ExecuteCommandRequest`.

### What the runtime does, and where each rule comes from

| Behaviour | Source |
|-----------|--------|
| The Cold Fold is the root beneath TUA. `INIT_CORE` is refused until an attached Cold Fold run shows the fold has formed (a COMPLETE plate 2 StalledFold step, from a real engine run). Tension sets curvature and echo sets spin_rate: `INIT_CORE` takes curvature from the tension at the fold step and spin_rate from the echo after the vacuum dynamo first spins, once. Band (HA-2 at the fold) is recorded in that hand-off and sets no core variable. Each attachment and the run that opened the gate are recorded in the history. | Conductor's decisions 2026-12-06 and 2026-12-07; spec section 0 |
| A command sets only its primary variables, with the values in `payload`. The runtime does not compute values. | Command-to-state table (`tau_schema.yaml`) |
| `LOAD_INVARIANTS` also accepts `invariants` (Ω Σ Φ objects). | `referenced_by: [LOAD_INVARIANTS, invariant_set]` |
| `CHECK_NUCLEUS`, `CHECK_GEOMETRY`, `CHECK_BOUNDARY` read and change nothing. | Command names; they list variables to check |
| The 15 commands in the Command Dependency Graph run only after their predecessor has succeeded once. The other five run at any time. Turn off with `enforce_flow=False`. | Command Dependency Graph (spec section 5) |
| `ROUTE_SIGNAL` checks C2 on the state before it runs. | C2 "before signal routing" |
| Every write must leave a state that passes the JSON Schema and the context's rules (default `nominal`). If it does not, the command fails and the state is unchanged. | State schema, C1 to C5 |
| Writing field_cohesion, geometry_stability or operator_phase also writes Σ.cohesion, Σ.stability or Φ.phase when invariants are present. | Conductor's decision 2026-12-05, rule C5 |
| An engaged override refuses write commands on its layer until it is released. Read-only checks, diagnostics and other layers keep running. | Conductor's decision 2026-12-07; `override_semantics` in `tau_schema.yaml` |
| Each diagnostic reports the C-rules bound to it (Core C1, Apex C2, Harmonic C3, Shell C4), with its corrective command and `override` (the OpenAPI `Diagnostic` fields). Inputs and thresholds stay `null`. C5 is listed in `unbound_rules` with its reason, so it shows up in `TauState.validate`, not in diagnostics. The spec loader refuses a rule that is neither bound nor listed, so the tests fail in CI if one is added without a decision. `diagnose(state)` runs the same checks on any state. | Conductor's decision 2026-12-07 (diagnostic ↔ layer ↔ C-rule); `rules:` and `unbound_rules` in `tau_schema.yaml` |
| The starting state must pass the schema and the context's rules, since every later write is held to them. | Same rules |
| One runtime can be shared between threads; each command, override change, diagnostic run and snapshot runs under one lock. History keeps every payload whole. | Runtime design |

## Not decided yet

These stay open in [`docs/OPEN_ISSUES.md`](docs/OPEN_ISSUES.md) and the runtime does not take a side:

- #2 which TAU commands each Einstein Engine operator (SPARK, RISE, TAU_OP, SIGMA, MERGE, FORK, CROWN) invokes. The relationship is decided: the operators sit above TAU and dispatch to TAU commands. Decided 2026-12-15: CROWN invokes FLQG₁ and FLQG₂ (`tau_runtime.einstein`). Until the mapping exists, the runtime accepts only the 20 TAU commands
- #3 TAU_OP's role (proposed only); it is an Einstein Engine operator, so it dispatches to TAU commands
- Decided: #1 TUA and TAU are the same and reversible
- #7 SIGMA as both invariant and operator
- #8 OpenAPI covers 5 of 20 commands
- Ω.identity_id, Ω.continuity_hash and Φ.reference_frame stay untyped; the runtime stores whatever is given

Both runtime choices are decided (2026-12-07): an engaged override blocks writes on its own layer only, and each diagnostic is bound to its layer's C-rule. Still open: which diagnostic, if any, owns C5.

## License

MIT, James Paul Stanley Jr. See [`../LICENSE`](../LICENSE).

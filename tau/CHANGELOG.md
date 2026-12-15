# TAU Architecture Changelog

## Unreleased
- Apex Engine state hardening (`tools/apex_engine.py`). New `validate_state()` checks a state document: only `source` and `activated` keys; each record is an ACTIVE record for FLQG1 or FLQG2 with exactly the expected fields, matching `STAGES`; no stage twice; FLQG2 only after FLQG1; timestamps ISO 8601 with a timezone and never going backwards. State is checked on load, in the constructor (which copies the records), before each activation and before each save. `save()` now writes a temp file in the same folder, flushes and fsyncs it, `os.replace`s it over the target, removes the temp file on failure, and fsyncs the folder on POSIX (best effort). The CLI prints invalid-state and file errors to stderr and exits 2 instead of a traceback; `--clear-state` no longer reads the old file, so it also recovers a corrupt one. `EinsteinEngine.invoke` reports a corrupt Apex state as a failed step. Not changed: FLQG stage order, operator mapping, CLI output text. Not added (open): locking for concurrent writers (one writer at a time is assumed), and persisting Apex state from `EinsteinEngine`.
- CROWN invokes FLQG₁ and FLQG₂ (Conductor's decision 2026-12-15, "CROWN"; OPEN_ISSUES #2). `tau_schema.yaml`: `command_mapping: {CROWN: ["apex:FLQG1", "apex:FLQG2"]}`. New `tau_runtime/einstein.py` (`EinsteinEngine`) dispatches an operator to its targets: TAU commands on a `TauRuntime`, or Apex stages (`apex:<STAGE>`) on `tools/apex_engine.py`. Mappings are checked when loaded (known operators, non-empty lists of distinct string targets, known Apex stages, known TAU commands with a runtime attached) and copied. Operators with no entry are refused. New `tools/apex_engine.py` implements `--activate FLQG1` and `--activate FLQG2` from `Phoenix/apex-engine/v2.1-cycles/cycle-invocation.md`, with that document's output text; other stages not implemented. CROWN's TAU commands and failure handling stay open.
- Runtime choices decided (Conductor 2026-12-07; OPEN_ISSUES #10): an engaged override blocks writes on its own layer only (`override_semantics`), and each diagnostic is bound to its layer's C-rule (`rules:` on each diagnostic in `tau_schema.yaml`). The spec loader now refuses a C-rule that is neither bound nor listed in `unbound_rules`, and refuses an `override_semantics` record that differs from the dispatcher. C5 is listed as unbound (owner not decided). Diagnostic output unchanged.
- Einstein Engine operators sit above TAU and dispatch to TAU commands (Conductor's decision 2026-12-07; OPEN_ISSUES #2 relationship decided, #3 TAU_OP category decided). `tau_schema.yaml`: `relation_to_tau_commands: dispatches`, `command_mapping: undefined`. Which commands each operator invokes, failure handling across several commands, and TAU_OP's role stay open. Runtime unchanged: it still accepts only the 20 TAU commands.
- TUA and TAU are the same and reversible (Conductor's decision 2026-12-07; OPEN_ISSUES #1 decided). Diagrams, the invariant chain, `tau_schema.yaml` (`decided_definitions.TUA_TAU`), the `cold_fold.py` docstring and both figures now show TUA ⇄ TAU instead of the earlier proposal (TAU = execution framework, TUA = invariant reference coordinate). Runtime behaviour unchanged. Older entries below are kept as written.
- spin_rate takes echo after the dynamo spins (Conductor's decision 2026-12-07, "After dynamo spins"): `INIT_CORE` now uses the echo at the first COMPLETE VacuumDynamo (plate 4) step after the fold (4 in the default run) instead of the fold-step echo (1), and is refused if the dynamo never spins. `ColdFoldRoot` adds `dynamo_step` and `echo_after_dynamo`; `echo_at_fold` stays as a record only. `backed_by_run` is no longer a constructor argument, so a `dataclasses.replace` copy of a genuine root cannot open the gate. Snapshot format 4; formats 1-3 still restore.
- (Superseded by the entry above: spin_rate now takes the echo after the dynamo spins.) Echo sets spin_rate (Conductor's decision 2026-12-07): `INIT_CORE` took ◎ spin_rate from the Cold Fold engine's echo at the fold step, once, alongside curvature from tension. `ColdFoldRoot` records `echo_at_fold`. The hand-off is read from `root.output_to_core_mapping` in `tau_schema.yaml`. Snapshot format 3 carries the new fields; format 2 snapshots and Cold Fold records saved before this change still restore, and older runtimes refuse format 3 cleanly. Unknown output names in the root mapping are refused when the spec loads. Band is recorded too: `ColdFoldRoot.band_at_fold` (HA-2 in the default run) appears in `INIT_CORE`'s hand-off record but sets no core variable (Conductor, 2026-12-07; `root.recorded_at_handoff`).

## tau_runtime 0.1.0 (2026-12-05)
- Files moved into the Phoenix-2.0-Apex-Edition repository under `tau/`: `schemas/`, `openapi/`, `docs/`, `examples/`, `tools/`. Schema contents unchanged.
- `validate_tau_state.py` is now `tau_runtime/validator.py` (CLI `python -m tau_runtime`, or `tools/validate_tau_state.py`). Same rules and output; adds context `always` (C3, C4, C5).
- New runtime: `TauState` (state model), `TauRuntime` (command dispatcher with flow order, C2 precheck, all-or-nothing writes, overrides, diagnostics, history), `save`/`load` (JSON snapshots).
- Tests (`tests/`) and a GitHub Actions workflow (`.github/workflows/tau.yml`).
- The Cold Fold is the root beneath TUA (Conductor's decision 2026-12-06): `ColdFoldRoot` runs the unchanged plate pipeline from `cold-fold-engine/`, and `INIT_CORE` is refused until the fold has formed. Tension sets curvature at `INIT_CORE`. Snapshot format 2 carries the Cold Fold run; saved runs are re-proved by re-running the engine. Spec section 0 and `root:` in `tau_schema.yaml` record the placement.
- From the Conductor's 2026-12-06 draft: `schemas/tau.schema.json` (TAU document with lifecycle state and audit trail; Ω Σ Φ kept as the agreed invariant objects), `contracts/tau-interface.yaml` (recon, maker, executor), `document_errors()`, ruff and coverage in CI, and a pre-commit config at the repository root scoped to `tau/`.

## [1.2.0] (proposed roadmap, not decided)
- ~~Define Ω Σ Φ as first-class invariant objects~~ done in 1.1.0 (see below); fuller field definitions still open.
- Add a separate operator schema for TAU_OP, SPARK, RISE, MERGE, FORK, CROWN, so the TAU runtime and the Einstein Engine operator vocabulary are linked by explicit contracts instead of inferred relationships (OPEN_ISSUES #2, #3).
- Note: SIGMA is in the Einstein Engine operator family but not in this list, and SIGMA is also an invariant name (OPEN_ISSUES #7).

## [1.1.0] 2026-12-05
- `tau-state-v1.1.0.schema.json`: per-layer state constraints (types and ranges) as written by the Conductor.
- Cross-field and context rules, enforced by `validate_tau_state.py` because JSON Schema can't express them:
  - C1 core_integrity ≥ 0.95 during nominal operation
  - C2 field_cohesion > 0.9 before signal routing
  - C3 identity_cohesion ≥ geometry_stability
  - C4 shell_integrity ≥ 0.95
- `identity_cohesion` formalized as number 0..1 on geometry.
- `tau-openapi-v1.1.0.yaml`: OpenAPI 3.1 TAU Runtime Interface (4 state GETs, 5 command POSTs). Validates with openapi-spec-validator.
- `tau_architecture.svg`: layer stack plus state dependency chain.
- `examples/`: one nominal state (valid) and one state that breaks all four rules.
- Invariants as first-class objects: `omega` (Identity persistence: identity_id, continuity_hash), `sigma` (Structural coherence: cohesion, stability), `phi` (Orientation and apex: reference_frame, phase). In the state schema, `tau-architecture-v1.1.0.schema.json` (defined, not yet required) and OpenAPI.
- Invariant dependencies: Ω → core_integrity, identity_cohesion; Σ → field_cohesion, geometry_stability, shell_integrity; Φ → operator_phase, phase_alignment, exposure_level; Ω + Σ + Φ → TUA → TAU.
- `invariant_set` now requires all three of OMEGA, SIGMA, PHI (OPEN_ISSUES #6 resolved).
- OpenAPI: added ExecuteCommandRequest/Response, invariant schemas, filled CoreState etc. from the state schema, plus GET /invariants/{omega,sigma,phi}, GET /diagnostics/, POST /override/. Diagnostic and OverrideRequest shapes derived from the diagnostic table.
- Σ.cohesion ≡ field_cohesion, Σ.stability ≡ geometry_stability, Φ.phase ≡ operator_phase (Conductor's decision). Typed, linked via `x-tau-alias`, enforced by new rule C5.
- `tau_architecture_full.svg` (+ PNG preview, generator `render_architecture_svg.py`): full architecture graph.

## [1.0.0] 2026-12-05
- JSON Schema `tau-architecture-v1.0.0.schema.json` and canonical instance `tau-v1.0.0.json`.
- Four TAU layers: core (8800 ◎), apex_engine (7100 ▲), geometry (8100 ∞), shell (8900 ◯).
- `identity_cohesion` added to geometry state (resolves OPEN_ISSUES #5 by naming).
- Known gap: `tau-v1.0.0.json` omits the required `diagnostics` and `overrides`; `tau-v1.0.0.complete.json` fills them from the diagnostic table and validates.

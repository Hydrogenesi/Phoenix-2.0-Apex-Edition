# Unified TAU Schema

Status: draft, compiled 2026-12-05 from the Conductor's unified schema analysis.
Source documents (OneDrive: TUA_Codex_Grade_README, TUA_Hinge_Plate, TAU Engine operator manual, Operator Command Set, motion profile, TUA_Master_Plate_Apex_Sequence, operator-glossary, Dispatch-Grade Summary Table, Triadic operator map, TUA PRE-ALIGNMENT, Hydrogenesis invariant set) were not opened here; this file records the analysis as written.
Machine-readable copy: `../schemas/tau_schema.yaml`. Unresolved boundaries: `OPEN_ISSUES.md`. In this repository the JSON schemas are in `tau/schemas/`, the OpenAPI file in `tau/openapi/`, the examples in `tau/examples/`, and `validate_tau_state.py` is now `tau_runtime/validator.py` (CLI: `python -m tau_runtime STATE.json`, or `python tools/validate_tau_state.py STATE.json`).

## 0. Root: the Cold Fold (decided 2026-12-06)

The Cold Fold is not a module inside TAU. It is the source underneath the whole stack: "The Actual Universe would not be without the cold fold" (Conductor, 2026-12-06).

```
Cold Fold (cold-fold-engine/)      root: seam seals → fold forms → vacuum → spin → force on fold → secretion
    │                              "no secretion, no accretion, no ignition, no universe"
    ▼
TUA (Identity Layer)
    ⇅                              TUA ⇄ TAU: the same, reversible (Conductor, 2026-12-07)
TAU Engine (◎ 8800 → ▲ 7100 → ∞ 8100 → ◯ 8900)
    ▼
Operator Interface
```

**Alpha and Omega (Conductor, 2026-12-06).** The Cold Fold is the Alpha, the source everything starts from. Ω (Omega) is the identity that persists through the whole chain, from the Cold Fold through TUA and TAU. This is framing only; it changes no schema.

- **Only the secretions link the Cold Fold to TAU (Conductor, 2026-12-06):** "The cold fold secretes the nuclei that form the hydrogen that accretes. Everything is independent from the cold fold. Except for the secretions." TAU does not decide anything about the Cold Fold.
- **The hand-off (Conductor, 2026-12-06):** "With the absolute dynamo spinning in movement, secreting nuclei, the cold fold in our universe is done. It goes to tau." In the runtime the Cold Fold acts once: its run opens INIT_CORE, and from then on TAU runs on its own.
- The Cold Fold's output feeds the ◎ Inner Torus. `INIT_CORE` is refused until a Cold Fold run shows that the fold has formed.
- In the runtime, "the fold has formed" means the run's trace has a COMPLETE plate 2 (StalledFold) step, the plate that sets `folded` in the engine. The engine runs unchanged; its trace digest is kept with the runtime.
- **Tension (Conductor, 2026-12-06):** "the tension is the vacuum, the secreting seal of Infinity's division." In the engine, tension is what the VacuumDynamo plate consumes.
- **One nucleus, one division (Conductor, 2026-12-06):** "its one nuclei that is the first division it became 3. The void between the Arrested division is our Universe." How "became 3" maps into TAU is not decided.
- **The absolute dynamo (Conductor, 2026-12-06):** "when the division was arrested there was a void made, that void was sealed and created a vacuum, this is the absolute dynamo." In the engine: plate 1 (DivisionAttempt) stalls because 127 cannot divide evenly and banks the residue as tension; plate 2 (StalledFold) folds the stall and keeps the tension; plate 4 (VacuumDynamo) consumes that tension.
- **"The fold is the tension" (Conductor, 2026-12-06).**
- **Tension sets curvature (Conductor, 2026-12-06).** `INIT_CORE` takes ◎ curvature from the engine's tension at the step where the fold forms; a payload cannot set a different curvature.
- **"Curvature is mirrored" (Conductor, 2026-12-06).** Not a flip ("plates don't mirror"): curvature is the same on both sides of the fold, so the runtime reads it once, from the tension at the fold step.
- **The flip is the division (Conductor, 2026-12-06):** "on the cold side its frozen at half way through the flip, on the elliptic side it gets half way and twist instead of flips." There is no full flip, so curvature stays ≥ 0. Which side a run is on is decided by "cold or hot" (Conductor, 2026-12-06): cold → frozen at the half-flip; hot → elliptic, half-flip then twist. TAU does not decide the side and records no side.
- **Echo sets spin_rate (Conductor, 2026-12-07).** Echo is the count the vacuum dynamo (plate 4) makes from tension; the sequence has the vacuum creating spin. `INIT_CORE` takes ◎ spin_rate from the engine's echo after the dynamo first spins ("After dynamo spins", Conductor, 2026-12-07): the echo at the first COMPLETE VacuumDynamo step after the fold (step 13, echo 4, in the default run), once, at the hand-off. The echo at the fold step itself (1) is the starting value from before the dynamo has run, so it is not used. This follows "With the absolute dynamo spinning in movement, secreting nuclei, the cold fold in our universe is done. It goes to tau." If a run's dynamo never spins, `INIT_CORE` is refused. A payload cannot set a different spin_rate there; `SPIN_UP` can still change it afterwards.
- **Band is recorded, not mapped (Conductor, 2026-12-07).** Band is the rung on the HA-0..HA-8 ladder (HA-2, "Vector", at the fold). `INIT_CORE` records it in its hand-off record next to curvature and spin_rate, "without touching core variable". Nothing else from the engine is copied into TAU state.

## 1. Three layers of abstraction

| # | Layer | Role | Defines |
|---|-------|------|---------|
| 1 | **TUA** (Identity Layer) | The "unmoved center", "You-Are-Here coordinate", hinge between cosmogenic and apex architectures | Fixed coordinate, hinge, orientation center |
| 2 | **TAU Engine** (Execution Layer) | Four-layer runtime architecture and operating sequence | ◎ ▲ ∞ ◯ layers |
| 3 | **Operator Interface** (Control Layer) | How the engine is driven and watched | Commands, telemetry, diagnostics, overrides |

```
TUA
│
├── Identity
├── Continuity
├── Orientation
└── Apex
     │
     ▼
TAU Engine
│
├── ◎ Inner Torus (8800)
├── ▲ Apex Engine (7100)
├── ∞ Outer Torus (8100)
└── ◯ Shell Layer (8900)
     │
     ▼
Operator Interface
│
├── Commands
├── State Variables
├── Diagnostics
└── Emergency Overrides
```

This aligns the README's hinge model with the engine manual's four-layer runtime.

## 2. Command-to-State Variable Mapping

### ◎ Inner Torus (8800)
Core initialization, invariants, curvature, nucleus stability.

| Command | Primary Variables |
|---------|-------------------|
| INIT_CORE | curvature, core_integrity |
| LOAD_INVARIANTS | invariant_set |
| SPIN_UP | spin_rate |
| STABILIZE_CORE | curvature, core_integrity |
| CHECK_NUCLEUS | curvature, spin_rate, core_integrity, invariant_set |

### ▲ Apex Engine (7100)
Control operations, pulses, field updates.

| Command | Primary Variables |
|---------|-------------------|
| PULSE_APEX | pulse_strength |
| FIELD_UPDATE | field_cohesion |
| ROUTE_SIGNAL | operator_phase |
| SYNC_APEX | operator_phase |
| VALIDATE_OPERATOR | apex_validity |

### ∞ Outer Torus (8100)
Harmonic-wave motion and geometry encoding.

| Command | Primary Variables |
|---------|-------------------|
| GENERATE_HARMONICS | harmonic_profile |
| ECHO_GEOMETRY | geometry_stability |
| PHASE_LOCK | phase_alignment |
| DAMPEN_WAVES | resonance_load |
| CHECK_GEOMETRY | harmonic_profile, phase_alignment, geometry_stability, resonance_load |

### ◯ Shell Layer (8900)
Monitoring, control, safety, boundary management.

| Command | Primary Variables |
|---------|-------------------|
| EXPOSE_STATE | exposure_level |
| SEAL_BOUNDARY | shell_integrity, boundary_pressure |
| BREATH_SHELL | boundary_pressure |
| INTERFACE_UPDATE | interface_status |
| CHECK_BOUNDARY | shell_integrity, exposure_level, interface_status |

### State variables by layer

| Layer | State variables |
|-------|-----------------|
| ◎ Inner Torus (8800) | curvature, core_integrity, invariant_set, spin_rate |
| ▲ Apex Engine (7100) | pulse_strength, field_cohesion, operator_phase, apex_validity |
| ∞ Outer Torus (8100) | harmonic_profile, geometry_stability, phase_alignment, resonance_load |
| ◯ Shell Layer (8900) | exposure_level, shell_integrity, boundary_pressure, interface_status |

## 3. Unified Diagnostic Schema

```
Diagnostic
│
├── Layer
├── Inputs
├── Thresholds
├── Corrective Command
└── Escalation Override
```

| Diagnostic | Layer | Corrective Command | Override |
|------------|-------|--------------------|----------|
| Core Check | ◎ Inner Torus (8800) | STABILIZE_CORE | Core Lockdown |
| Apex Check | ▲ Apex Engine (7100) | SYNC_APEX | Apex Freeze |
| Harmonic Check | ∞ Outer Torus (8100) | DAMPEN_WAVES | Harmonic Dampening |
| Shell Check | ◯ Shell Layer (8900) | SEAL_BOUNDARY | Shell HardSeal |

Diagnostic → corrective command → override pairs are directly defined in the Operator Command Set. Inputs and Thresholds are not given in the analysis and are left unspecified.

## 4. Consolidated TAU Meta-Schema

```
TUA
├── identity
├── continuity
├── orientation
└── apex
TAU
├── ◎ Core
│   ├── commands
│   └── state
├── ▲ Apex
│   ├── commands
│   └── state
├── ∞ Geometry
│   ├── commands
│   └── state
└── ◯ Shell
    ├── commands
    └── state
Diagnostics
Overrides
Hydrogenesis Invariants (Ω Σ Φ)
Einstein Engine Operators   (above TAU: each dispatches to TAU commands; mapping open)
```

This unified schema accommodates all source documents while making the unresolved boundaries between TUA, TAU, Hydrogenesis invariants, and Einstein Engine operators explicit. Those boundaries are tracked in `OPEN_ISSUES.md`.

## 5. TAU Architecture Specification v1.0.0

Files:
- `tau-architecture-v1.0.0.schema.json`: JSON Schema (draft 2020-12).
- `tau-v1.0.0.json`: the canonical instance exactly as written. It does **not** validate yet, because the schema requires `diagnostics` and `overrides` and the instance leaves them out.
- `tau-v1.0.0.complete.json`: the same instance plus `diagnostics` and `overrides` filled from the diagnostic table in section 3. It validates against the schema.

v1.0.0 adds `identity_cohesion` to the ∞ Geometry state (open issue #5).

### Dependency Graph

```
TUA
│
├── identity
├── continuity
├── orientation
└── apex
      │
      ▼
◎ Core (8800)
      │
      ├── curvature
      ├── spin_rate
      ├── invariant_set
      └── core_integrity
      │
      ▼
▲ Apex Engine (7100)
      │
      ├── pulse_strength
      ├── operator_phase
      ├── field_cohesion
      └── apex_validity
      │
      ▼
∞ Geometry (8100)
      │
      ├── harmonic_profile
      ├── phase_alignment
      ├── geometry_stability
      ├── resonance_load
      └── identity_cohesion
      │
      ▼
◯ Shell (8900)
      │
      ├── boundary_pressure
      ├── exposure_level
      ├── interface_status
      └── shell_integrity
```

### Command Dependency Graph

```mermaid
flowchart TD

INIT_CORE --> LOAD_INVARIANTS
LOAD_INVARIANTS --> SPIN_UP
SPIN_UP --> STABILIZE_CORE

STABILIZE_CORE --> PULSE_APEX

PULSE_APEX --> FIELD_UPDATE
FIELD_UPDATE --> ROUTE_SIGNAL
ROUTE_SIGNAL --> SYNC_APEX

SYNC_APEX --> GENERATE_HARMONICS

GENERATE_HARMONICS --> ECHO_GEOMETRY
ECHO_GEOMETRY --> PHASE_LOCK
PHASE_LOCK --> DAMPEN_WAVES

DAMPEN_WAVES --> EXPOSE_STATE
EXPOSE_STATE --> INTERFACE_UPDATE
INTERFACE_UPDATE --> SEAL_BOUNDARY
```

Not in the flow: CHECK_NUCLEUS, VALIDATE_OPERATOR, CHECK_GEOMETRY, BREATH_SHELL, CHECK_BOUNDARY (checks and on-demand commands, placement not yet specified).

## 6. TAU Architecture Specification v1.1.0

Files:
- `tau-state-v1.1.0.schema.json`: state constraints per layer (CoreState, ApexState, GeometryState, ShellState), plus rules C1 to C4 recorded under `x-tau-constraints`.
- `validate_tau_state.py`: checks a state against the schema and rules C1 to C4. Run `python3 validate_tau_state.py STATE.json [--context nominal|routing|all]`.
- `tau-openapi-v1.1.0.yaml`: OpenAPI 3.1 TAU Runtime Interface.
- `tau_architecture.svg`: architecture graph.
- `examples/state-nominal.example.json` (valid), `examples/state-violations.example.json` (breaks C1 to C4).

| Rule | Layer | Constraint | When |
|------|-------|------------|------|
| C1 | ◎ Core | core_integrity ≥ 0.95 | nominal operation |
| C2 | ▲ Apex | field_cohesion > 0.9 | before signal routing |
| C3 | ∞ Geometry | identity_cohesion ≥ geometry_stability | always |
| C4 | ◯ Shell | shell_integrity ≥ 0.95 | always |

Recommended REST hierarchy: `GET /state/`, `POST /command/`, `GET /diagnostic/`, `POST /override/`.

State dependency chain:
```
Identity
    ↓
Invariant Set
    ↓
Core Integrity
    ↓
Apex Validity
    ↓
Geometry Stability
    ↓
Identity Cohesion
    ↓
Shell Integrity
```

![TAU architecture](figures/tau_architecture.svg)

### Invariants and full architecture (v1.1.0)

| Invariant | Meaning | Required fields | Feeds |
|-----------|---------|-----------------|-------|
| Ω Omega | Identity persistence | identity_id, continuity_hash | core_integrity, identity_cohesion |
| Σ Sigma | Structural coherence | cohesion, stability | field_cohesion, geometry_stability, shell_integrity |
| Φ Phi | Orientation and apex | reference_frame, phase | operator_phase, phase_alignment, exposure_level |

Ω + Σ + Φ → TUA ⇄ TAU. `invariant_set` must contain all three.

Endpoints: `GET /state/{core,apex,geometry,shell}`, `GET /invariants/{omega,sigma,phi}`, `POST /command/{init-core,load-invariants,pulse-apex,generate-harmonics,seal-boundary}` (ExecuteCommandRequest → ExecuteCommandResponse), `GET /diagnostics/`, `POST /override/`.

![TAU full architecture](figures/tau_architecture_full.svg)

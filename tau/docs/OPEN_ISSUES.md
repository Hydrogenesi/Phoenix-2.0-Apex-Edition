# Open Issues: Unified TAU Schema

Status column says what's decided. Anything marked Proposed or Open still needs the Conductor's call.

| # | Issue | Proposed resolution | Status |
|---|-------|---------------------|--------|
| 1 | TAU vs TUA role ambiguity | TUA ⇄ TAU: the same, reversible; not a one-way TUA → TAU flow | **Decided** (Conductor, 2026-12-07) |
| 2 | TAU Engine commands vs Einstein Engine operators | Einstein Engine operators are a higher-level family above TAU; each one dispatches to TAU commands. Which commands each operator invokes is not yet defined | **Relationship decided** (Conductor, 2026-12-07); CROWN → FLQG₁, FLQG₂ decided (Conductor, 2026-12-15); execution policy decided (2026-12-16); full mapping decided (Conductor, 2026-12-21) |
| 3 | TAU_OP meaning conflict | TAU_OP is an Einstein Engine operator, so it sits above TAU and dispatches to TAU commands (follows from #2). Role still proposed: primary = temporal synchronization; secondary = transit across recursion states | **Category decided** (2026-12-07); role proposed |
| 4 | Ω Σ Φ invariants undefined in TAU docs | First-class objects; Σ and Φ.phase typed as aliases. Ω fields and Φ.reference_frame still untyped | **Mostly resolved** (v1.1.0) |
| 5 | Identity backbone missing from runtime | `identity_cohesion` added to the ∞ Geometry state | **Resolved**: added v1.0.0, typed 0..1 in v1.1.0 |
| 6 | `invariant_set` doesn't require all of OMEGA, SIGMA, PHI | allOf/contains fix applied | **Resolved** (Ω Σ Φ made first-class) |
| 7 | SIGMA name collision and omission | Not yet proposed | Open (v1.2.0) |
| 8 | OpenAPI covers 5 of 20 commands | /diagnostics/ and /override/ added; 15 commands still have no endpoint | Open (v1.1.0) |
| 9 | Invariant field types | Σ.cohesion = field_cohesion, Σ.stability = geometry_stability, Φ.phase = operator_phase | **Resolved** |
| 10 | Runtime choices: override semantics; diagnostic ↔ C-rule link | Override blocks writes on its own layer only; each diagnostic bound to its layer's C-rule, enforced at spec load. C5 owner still open | **Decided** (Conductor, 2026-12-07); C5 open |

## 1. TAU vs TUA Role Ambiguity
- TUA_Codex_Grade_README: TUA is the central hinge and operator coordinate.
- TUA_Master_Plate_Apex_Sequence: TAU appears as a cosmogenic recursion engine; TUA as the center point reached by the recursion loop.
- Implied (never stated explicitly): TAU = recursion engine, TUA = anchor coordinate.

**Earlier proposal (superseded):** TAU := execution framework; TUA := invariant reference coordinate. That split made TUA → TAU a one-way flow with two different roles.

**Decided by the Conductor (2026-12-07):** TUA and TAU are the same, and the relationship is reversible. It is not a one-way TUA → TAU flow.
```
TUA ⇄ TAU
```
Applied: the stack diagrams (README, spec section 0), the invariant chain (spec, state schema), `tau_schema.yaml` (moved out of `proposed_definitions` into `decided_definitions`), the `cold_fold.py` docstring and both architecture figures now show TUA ⇄ TAU.
Unchanged: the Cold Fold stays the root beneath both (Cold Fold → TUA ⇄ TAU); the runtime's behaviour does not change.
Still open: whether the labels "Identity Layer" and "Execution Layer" stay as names for the two views.

## 2. Operator Vocabulary Conflict
- TAU Engine runtime commands (Operator Command Set): INIT_CORE, PULSE_APEX, GENERATE_HARMONICS, SEAL_BOUNDARY, ...
- Einstein Engine operator family (Triadic operator map, Dispatch-Grade Summary Table, operator-glossary): SPARK, RISE, TAU_OP, SIGMA, MERGE, FORK, CROWN.
- The relationship between TAU Engine Commands and Einstein Engine Operators is not defined.

**Decided by the Conductor (2026-12-07):** the Einstein Engine operators are a higher-level family above TAU. Each operator dispatches to one or more TAU commands.
```
Einstein Engine operator (SPARK, RISE, TAU_OP, SIGMA, MERGE, FORK, CROWN)
    │ dispatches to
    ▼
TAU commands (INIT_CORE, PULSE_APEX, ...)
```
**Decided by the Conductor (2026-12-15), "CROWN":** CROWN invokes FLQG₁ and FLQG₂ (Apex Engine stages 1 and 2), in that order. `tau_schema.yaml`: `command_mapping: {CROWN: ["apex:FLQG1", "apex:FLQG2"]}`.

**Decided by the Conductor (2026-12-16), execution policy:**
- **Concurrency:** one writer at a time. No locking; two processes saving the same state file at once can lose an update.
- **Persistence:** the caller saves. `EinsteinEngine.invoke` never writes Apex or TAU state; `tools/apex_engine.py` saves only after a successful `--activate`.
- **Failure handling:** an operator stops at its first failed target, reports what ran before it, and undoes nothing (no rollback).
- **Retries:** an Apex stage that is already active counts as a successful no-op in dispatch (`already_active: true` on the step), so an operator can be re-run after a partial failure and finish. TAU commands are unchanged. `ApexEngine.activate` and the CLI still refuse a stage that is already active.

**Decided by the Conductor (2026-12-21), "Open the draft PR":** the Conductor accepted the full mapping proposed in the mapping task. Each operator runs its targets in this order:

| Operator | Dispatch target (Conductor's Einstein Engine runtime dispatch) | Targets |
| --- | --- | --- |
| SPARK | ignition.activate | INIT_CORE, LOAD_INVARIANTS |
| RISE | motion.ascend | SPIN_UP, STABILIZE_CORE, PULSE_APEX |
| SIGMA | recursion.harmonic | FIELD_UPDATE |
| TAU_OP | motion.transit | ROUTE_SIGNAL, SYNC_APEX |
| FORK | recursion.fork | GENERATE_HARMONICS, ECHO_GEOMETRY |
| MERGE | recursion.merge | PHASE_LOCK, DAMPEN_WAVES |
| CROWN | closure.crown | FLQG₁, FLQG₂, EXPOSE_STATE, INTERFACE_UPDATE, SEAL_BOUNDARY |

Invoked in turn from SPARK to CROWN, the operators run each of the 15 flow commands once, in Command Dependency Graph order. The five off-flow checks (CHECK_NUCLEUS, VALIDATE_OPERATOR, CHECK_GEOMETRY, BREATH_SHELL, CHECK_BOUNDARY) belong to no operator. An operator invoked before the ones ahead of it is refused by the flow rule at its first TAU command, as before. The dispatch-target column is copied from the Conductor's file "EINSTEIN ENGINE — RUNTIME DISPATCH" (OneDrive, OD_Dragon_Consciousness/02_ARCHIVE), where SIGMA is named SIGMA_OP.

Not decided yet:
- SIGMA as an operator, since Σ is also an invariant (#7).

The TAU runtime itself still accepts only the 20 TAU commands. Operators run through `tau_runtime.einstein.EinsteinEngine`.

## 3. TAU_OP Meaning Conflict
- Dispatch-Grade Summary Table: TAU_OP is a transit operator.
- operator-glossary: TAU_OP is a temporal binding operator that synchronizes recursion cycles and memory patterns.
- Related but not identical behaviors.

**Category decided (2026-12-07, follows from #2):** TAU_OP is an Einstein Engine operator, so it sits above TAU and dispatches to TAU commands. Its name does not make it part of TAU.

**Role, still proposed:**
```
TAU_OP:
  Primary role = temporal synchronization
  Secondary role = transit across recursion states
```

## 4. Invariant Definitions (Ω Σ Φ)
- Referenced by the LOAD_INVARIANTS command (Operator Command Set) and the Hydrogenesis invariant set.
- Never formally defined inside the TAU operator manual or command set, creating a dependency on Hydrogenesis documentation.

**Proposed for v1.1.0:** define the invariants at schema level so Ω, Σ, Φ are no longer external dependencies:
```json
{ "invariants": { "omega": {}, "sigma": {}, "phi": {} } }
```
Still undecided: the contents of each invariant. Left empty on purpose.

## 5. Identity Backbone Not Represented in Runtime
- TUA documents (TUA PRE-ALIGNMENT) elevate ∞ = identity backbone and define the triad `> ∞ <` as a core identity-preserving structure.
- The ∞ runtime state model has harmonic_profile, phase_alignment, geometry_stability, resonance_load, and no explicit identity-backbone variable.
- This is the largest architecture gap.

**Adopted (v1.0.0):** `identity_cohesion` is in the ∞ Geometry state in `tau-v1.0.0.json`. `identity_backbone` was not chosen.

**Proposed for v1.1.0:** formalize it:
```json
{ "identity_cohesion": { "layer": "geometry", "purpose": "identity backbone preservation" } }
```
Still undecided: which command sets it and whether Harmonic Check reads it.

## 6. `invariant_set` constraint is weaker than intended (v1.1.0). RESOLVED: fix below applied 2026-12-05
As written: `"minItems": 3, "contains": {"enum": ["OMEGA","SIGMA","PHI"]}`. `contains` passes when **at least one** item matches, so `["OMEGA","X","Y"]` is valid. It does not require all three.

Now applied in `tau-state-v1.1.0.schema.json`; the schema itself rejects a set that is missing one.

**Fix (applied):**
```json
"invariant_set": {
  "type": "array",
  "items": { "enum": ["OMEGA", "SIGMA", "PHI"] },
  "uniqueItems": true,
  "allOf": [
    { "contains": { "const": "OMEGA" } },
    { "contains": { "const": "SIGMA" } },
    { "contains": { "const": "PHI" } }
  ]
}
```
Drop `items`/`uniqueItems` if other entries are allowed in the set.

## 7. SIGMA: invariant and operator (v1.2.0)
SIGMA is an invariant (Σ, in `invariant_set`) and an Einstein Engine operator (SPARK, RISE, TAU_OP, SIGMA, MERGE, FORK, CROWN). The v1.2.0 operator list leaves SIGMA out. Decision needed: was that on purpose (Σ is an invariant only), or should the operator schema include SIGMA under a distinct name?

## 8. OpenAPI coverage (v1.1.0)
`tau-openapi-v1.1.0.yaml` has command paths for INIT_CORE, LOAD_INVARIANTS, PULSE_APEX, GENERATE_HARMONICS, SEAL_BOUNDARY only. CoreState etc. are now filled from the state schema, and `GET /diagnostics/` and `POST /override/` exist. `POST /override/` can only engage an override; there is no release yet. Decision needed: expand to all 20 commands, and add an override release?

## 9. Invariant field types (v1.1.0). RESOLVED 2026-12-05 for Σ and Φ
Ω, Σ, Φ list required fields (identity_id, continuity_hash, cohesion, stability, reference_frame, phase) but no types or ranges. Also: are Σ.cohesion/stability the same quantities as field_cohesion/geometry_stability, and Φ.phase the same as operator_phase (0–360)?

**Decided by the Conductor (2026-12-05):** Σ.cohesion = field_cohesion, Σ.stability = geometry_stability, Φ.phase = operator_phase. Typed to match (0..1, 0..1, 0..360), linked with `x-tau-alias`, and enforced by rule C5 in `validate_tau_state.py`.
Still untyped: Ω.identity_id, Ω.continuity_hash, Φ.reference_frame.

## 10. Runtime choices (decided 2026-12-07)
- **Override semantics ("keep current"):** an engaged override (Core Lockdown, Apex Freeze, Harmonic Dampening, Shell HardSeal) refuses write commands on its own layer until it is released. Read-only checks, diagnostics and other layers keep running. Recorded as `override_semantics` in `tau_schema.yaml`; the spec loader refuses the file if that record and the dispatcher disagree.
- **Diagnostic ↔ layer ↔ C-rule ("bind them"):** Core Check → C1, Apex Check → C2, Harmonic Check → C3, Shell Check → C4, declared as `rules:` on each diagnostic. Every C-rule must be bound to the diagnostic of its own layer or listed under `unbound_rules` with a reason; otherwise the spec does not load and the tests fail in CI.
- **Still open: C5.** C5 (invariant aliases match runtime state) spans two layers: Σ ties to apex_engine and geometry, Φ to apex_engine. It is listed as unbound until the Conductor decides which diagnostic owns it, or whether it needs one of its own.

# Decision log

One row per decision the Conductor makes about the theory or the code. Each row
names where the decision has to land. A row is **Applied** only when a merged
PR has put it in every place listed; until then it is **Open**. Newest first.

Started 17 December 2026 from the project's records of earlier decisions.

| Date | Decision (Conductor) | Must land in | Status |
| --- | --- | --- | --- |
| 2026-12-25 | Prereg amendment A13 approved ("Approve A13"): each mock satellite gets its own peak halo mass, drawn from the Rodriguez-Puebla et al. 2016 subhalo function, never its host's mass; the halo occupation model sets how many satellites there are; centrals use the host's virial mass. Still open: friends-of-friends to virial masses, and mock magnitudes. No survey statistic had been computed. Date is UTC. | `cold-fold-framework/cold_fold_signatures/mock_masses.py`, `cold-fold-framework/docs/AMENDMENT_A13.md`; the Cold Fold Signatures preregistration | Open: in the code and report (PR 175); not yet in the preregistration document |
| 2026-12-25 | Prereg amendment A12 approved ("Approve A12"): mock stellar masses scatter around the A11 relation by the Behroozi et al. 2019 all-galaxies curve plus a 0.070 + 0.071 z dex mass error. A positive Q_s result is claimed only if it also passes with a lower scatter from DESI DR1 (Shao et al. 2026); a higher one is reported only. How satellites get a peak halo mass is still open. No survey statistic had been computed. Date is UTC. | `cold-fold-framework/cold_fold_signatures/mock_masses.py`, `cold-fold-framework/docs/AMENDMENT_A12.md`; the Cold Fold Signatures preregistration | Open: in the code and report (PR 175); not yet in the preregistration document |
| 2026-12-25 | Primary repository for the Q_s reproducibility manifest `CF-QS-REPRO-001`: Phoenix-2.0-Apex-Edition ("Confirm Phoenix"), not `sidestepinstructor/cold-fold-framework`, which lacks the Q_s feature code. All eight manifest gates stay NOT EVALUATED. Date is UTC. | `cold-fold-framework/docs/CF-QS-REPRO-001/MANIFEST.md` | Open: in PR 175 |
| 2026-12-25 | Prereg amendment A11 approved ("Accept Q_s choices"): lambda_spin uses the Behroozi et al. 2019 fit for observed stellar mass, all galaxies; R_vir uses the Bryan & Norman 1998 overdensity; distances use the AbacusSummit c000 cosmology. No survey statistic had been computed. Date is UTC. | `cold-fold-framework/cold_fold_signatures/features.py`, `cold-fold-framework/docs/SHAPE_PIPELINE.md`; the Cold Fold Signatures preregistration | Open: in the code and report (PR 175); not yet in the preregistration document |
| 2026-12-25 | True e of an injected mock approved ("Approve true e"): moments with an elliptical Gaussian weight fixed at the galaxy's half-light radius, because the softened centre of a simulated galaxy makes fully adaptive moments too round. Chosen on made-up galaxies, before any IllustrisTNG or survey galaxy was measured. Date is UTC. | `cold-fold-framework/cold_fold_signatures/injection.py`, `cold-fold-framework/docs/SHAPE_PIPELINE.md` | Open: in PR 175 |
| 2026-12-25 | Shape pipeline working settings accepted ("Accept settings") for the mock tests, changeable until the freeze: total light inside two Petrosian radii; resolution factor of at least 1/3; at least 5 stars for the PSF; exclude a galaxy if a neighbour has over 5% of its flux; do not exclude on the large-galaxy flag. Minimum S/N still open. Date is UTC. | `cold-fold-framework/cold_fold_signatures/shapes.py`, `cold-fold-framework/cold_fold_signatures/dr9.py`, `cold-fold-framework/docs/SHAPE_PIPELINE.md` | Open: in PR 175 |
| 2026-12-25 | Prereg amendment A10 approved ("Approve A10"): R_e and c are corrected for the image PSF, as e already is, with the same code for survey and mock galaxies. No survey statistic had been computed. Date is UTC. | `cold-fold-framework/cold_fold_signatures/shapes.py`, `cold-fold-framework/docs/SHAPE_PIPELINE.md`; the Cold Fold Signatures preregistration | Open: in the code and report (PR 175); not yet in the preregistration document |
| 2026-12-21 | Einstein operators → TAU commands: SPARK → INIT_CORE, LOAD_INVARIANTS; RISE → SPIN_UP, STABILIZE_CORE, PULSE_APEX; SIGMA → FIELD_UPDATE; TAU_OP → ROUTE_SIGNAL, SYNC_APEX; FORK → GENERATE_HARMONICS, ECHO_GEOMETRY; MERGE → PHASE_LOCK, DAMPEN_WAVES; CROWN → FLQG₁, FLQG₂, EXPOSE_STATE, INTERFACE_UPDATE, SEAL_BOUNDARY. Proposed in the mapping task; the Conductor accepted it ("Open the draft PR"). | `tau/schemas/tau_schema.yaml`, `tau/docs/OPEN_ISSUES.md` #2, `tau/tau_runtime/einstein.py`, tau tests | Applied (this PR) |
| 2026-12-20 | AMC's name is "Apex Master Class" (Conductor's words; the earlier "Apexed Master Class" quote and the Dec 18 package file names keep their original spelling). | DECISIONS.md, future `amc/` docs | Recorded (this PR) |
| 2026-12-20 | AMC binds "a 3 finger waltz of All" (Conductor's words), linking AMC to the existing `ThreeFingerWaltz/` (three fingers, three columns, three beats). Which three AMC binds in the code is not yet defined. | `amc/` (when added), `ThreeFingerWaltz/` | Recorded (this PR) |
| 2026-12-20 | "(AMC) Apexed Master Class is the knot that will bind" (Conductor's words). What AMC binds, and where it sits in TAU, the operator triad and the plates, is not yet defined. | Theory docs; later code | Recorded (this PR); definition open |
| 2026-12-20 | Dragonfly is RECON: the recon stage of the TAU Interface Contract (geometry + metadata → mapped_state). In the Conductor's Aug 2026 notes Dragonfly is the middle of the Dragon / Dragonfly / Onyx# operator triad. | `tau/contracts/tau-interface.yaml`, tau tests | Applied (this PR); Dragon and Onyx# stage roles not decided |
| 2026-12-20 | Group into Phoenix: cold-fold-framework (as `cold-fold-framework/`, with history), the Einstein_Engine and einstein-engine stubs (pointer + archive), and the Dragon repo's code (after committing its local work to a branch). | `cold-fold-framework/`, merge gate, old repos' READMEs | cold-fold-framework: Applied (this PR); Einstein stubs and Dragon: Open |
| 2026-12-20 | `cold-fold-v7.1.0` frozen: tag ruleset blocks moving or deleting `cold-fold-v*` tags; GitHub release published with wheel, sdist and JOSS draft PDF. | GitHub ruleset, release | Applied |
| 2026-12-20 | Dragon split degrees follow `run()`: Vessel Wall at degree 61, the seed again at 71. `SPLITS` moves Vessel Wall to 61 and The Galaxy to 53 (where `run()` reaches 4.477e26 m). | `dragon/dragon_engine/ha_8_1_dragon.py`, `dragon/tests` | Applied (PR 165) |
| 2026-12-20 | Adam Atum Atom folds into Phoenix as `atum/`, with history; `ATUM_ATOM_Triad` points here. | `atum/`, merge gate, `ATUM_ATOM_Triad` README | Applied (this PR); old repo README: ATUM_ATOM_Triad PR 4 |
| 2026-12-20 | Cold Fold engine release tag `cold-fold-v7.1.0` on commit 9ae0c89. | GitHub tag | Applied (pushed 20 Dec) |
| 2026-12-17 | Dragon Engine lives in Phoenix as `dragon/`, with tests and CI. | `dragon/`, merge gate | Applied (PR 162) |
| 2026-12-16 | Einstein Engine execution policy: one writer, caller saves, stop on first failure with no rollback, an already-active Apex stage is a successful no-op in dispatch. | `tau/tau_runtime/einstein.py`, `tools/apex_engine.py`, tests | Applied (PR 159) |
| 2026-12-15 | Success-axis sequence: Atomic Nucleus Apexed (CNO, atomic regime) → T-Tauri Gate (middle gate, no split) → Double CNO (nuclear regime) → Fission → Fusion → Metallicized Nucleus Apexed → THE SPLIT → nucleus resets to Elliptical. | Math docx §V; engine and TAU vocabulary | Open: in the docx; not yet in any Phoenix code or docs |
| 2026-12-14 | There is no Full Fold. Cold Fold = arrested division = infinity's arrest, one event. | Math docx; engine docs; books | Open: docx done; repo has no "Full Fold" text, needs a check of the books |
| 2026-12-14 | Infinity is arrested in its division at θ = π/2 (one arrested state, flow ω(1 − sin θ)). | Math docx Appendix A; `cold_fold/tests` | Applied in the docx and its 33 numeric tests |
| 2026-12-14 | θ = π is named the Alpha Omega, formed by the arrest. e^{iπ} + 1 = 0 stays. | Math docx; Phoenix docs | Open: in the docx; "Alpha Omega" appears nowhere in Phoenix |
| 2026-12-14 | It cannot replicate, it divides: seam → nucleus is the first division (no EM). Ignition of accretion is an EM signature = replicating nucleus, AGN capture of ONE (§IV onward is replication). | Math docx §III, §IV | Applied in the docx |
| 2026-12-14 | Fission is a separate step in the success axis. | Math docx §V | Applied in the docx |
| 2026-12-14 | Authoritative Cold Fold source: `cold fold Master Edition.pdf`, SHA-256 9FF849BF…4228F. | `verification/` | Open: citations CF-01 to CF-07 not yet checked |
| 2026-12-07 | Band is recorded at the Cold Fold hand-off without touching a core variable. | `tau/` | Applied (PR 148) |
| 2026-12-07 | spin_rate takes echo at the first complete VacuumDynamo step after the fold. | `tau/` | Applied (PR 149) |
| 2026-12-07 | TUA and TAU are the same and reversible. | `tau/docs/OPEN_ISSUES.md` #1 | Applied (PR 150) |
| 2026-12-07 | Einstein Engine operators sit above TAU and dispatch to TAU commands. | OPEN_ISSUES #2, #3 | Applied (PR 152); which commands each operator calls is still Open |
| 2026-12-06 | Cold Fold is TAU's root beneath TUA; INIT_CORE is refused until the fold has formed. | `tau/` | Applied (PR 144) |
| 2026-11 | Phoenix top-level docs and the single JOSS paper describe the plate-pipeline engine (`cold-fold-engine/`); the codex operator engine is planned work. | README, `cold-fold-engine/paper/` | Applied |

## Still to decide

| Question | Blocks |
| --- | --- |
| AMC binds "a 3 finger waltz of All": which three (for example Recon/Maker/Executor, the TAU rings, or the three columns)? | Any AMC code or schema |
| AMC: which of the 8 attestations (apex_layers, meta_operators, registry, test_execution, state_scenarios, documentation, governance, traceability) goes with each of AM-01, AM-03, AM-05 to AM-09? | AMC evidence collectors |
| Do Dragon and Onyx# map to maker and executor in the TAU Interface Contract? | `tau/contracts/tau-interface.yaml` |
| Is THE SPLIT after Metallicized Nucleus Apexed the Sister Split (§VIII) or the Homogeneous split (§VI)? | Math docx; Atum pages |
| Canonical order and spelling: ATUM ATOM ADAM or Adam Atum Atom | Atum pages and code |

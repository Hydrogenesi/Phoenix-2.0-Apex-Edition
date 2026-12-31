# Cold Fold Signatures: OSF Preregistration Review

> **Update, December 2026:** the study is now registered on OSF: [doi.org/10.17605/OSF.IO/BE5KC](https://doi.org/10.17605/OSF.IO/BE5KC).
> The review below was written before registration and is kept as written.

**Status: working draft; not ready to submit.** This document records the
preregistration's current decision conflicts and the text that can be carried
forward without resolving choices reserved for the author.

## Stable study description

This observational, confirmatory study compares three preregistered survey
statistics with survey-matched mock distributions: galaxy handedness (`H`),
group-boundary profile slope (`B`), and a structural-feature statistic
currently named `Q_s`. It tests these observable signatures against a specified
mock null; it does not directly test the proposed Cold Fold causal chain.

The draft identifies Galaxy Zoo DESI v1.0.1 on Legacy Surveys DR8 images with
DESI DR1 redshifts as the primary survey, and SDSS DR17 spirals selected by
Galaxy Zoo 2 as the replication sample. It specifies 0.02 <= z < 0.10, four
redshift bins, 10,000 FastPM mock surveys, master seed 20261203, 20 calibration
phases, five held-out phases, and Holm-Bonferroni family-wise error control at
0.01. These remain subject to the blockers below and to a final author review.

## Decisions that must be reconciled before submission

1. **`Q_s` has two incompatible definitions.** The Freeze decision calls it
   `tr(Sigma_mock) / tr(Sigma_obs)`, while the blocker and Variables sections
   define it as the squared off-diagonal Frobenius distance between correlation
   matrices. These statistics have different scales, null values, and
   interpretations. The draft must retain one definition consistently.
2. **The `Q_s` null and effect threshold conflict.** The correlation-distance
   version has a population equality null of zero; the checklist instead says
   `Q_s = 1`; the smallest-effect section says `Q_s >= 1.10` and describes a
   9.1% scatter reduction, which does not follow from a squared correlation
   discrepancy. Reconcile all three statements after fixing the estimand.
3. **The mock reference distribution for `Q_s` is unspecified.** Define exactly
   how a `Q_s` value is computed for each null realization, including whether
   the reference correlation matrix is estimated from an independent mock
   partition. Do not compare every mock with a reference that includes itself.
4. **The fallback cannot yet support the stated significance threshold.**
   Twenty-five phases are not 1,000 independent blocks. State the resampling
   unit, the valid p-value resolution, and how the fallback can meet the
   Holm-adjusted threshold (as low as 0.01/3). Do not treat cones from the same
   phase as independent draws.
5. **The `B` estimator is not frozen.** Specify the smoothing/profile model,
   fitting objective, handling of empty radial shells, uncertainty treatment,
   and what happens if no richness bin contains 500 eligible groups. The
   current text both says sparse bins are merged or omitted and selects the
   richest qualifying bin.
6. **Feature construction and missingness need executable rules.** Resolve the
   mass and radius definitions (including the redshift dependence and units of
   `R_vir`), survey/mock measurement transforms, invalid values, and exclusions
   before unblinding.
7. **Mock adequacy needs a reproducible report.** Define how the validation
   intervals account for dependence among 10,000 mocks generated from only 20
   calibration phases, and provide prespecified adequacy criteria for
   selection, measurement error, and spatial dependence.
8. **Record completed Freeze decisions accurately.** The front-matter table
   labels some decisions "Decided" while the submission checklist still leaves
   them unticked. Confirm dates and exact text; do not imply OSF submission or
   preregistration-before-analysis until the author verifies those facts.

## Candidate OSF text (conditional on resolving the blockers)

### Research questions and hypotheses

- **H1 (handedness):** Is the full-sample `H` statistic outside the central
  range of its preregistered mock null? Two-sided; null centered at zero.
- **H2 (boundary):** Is `B` lower than its mock null, indicating a steeper
  boundary under the frozen estimator? Lower-tail test.
- **H3 (structural feature statistic):** Does the frozen `Q_s` estimand exceed
  its preregistered mock null? Upper-tail test. **The estimand, null, and
  effect threshold must be made consistent before this item is submitted.**

### Design and sampling

Observational, confirmatory comparison of each survey statistic to an
identically processed null ensemble. Primary sample: Galaxy Zoo DESI v1.0.1
spirals on Legacy Surveys DR8 images with DESI DR1 redshifts. Replication:
SDSS DR17 spirals selected by Galaxy Zoo 2, with winding labels derived from
Galaxy Zoo 1 votes. The draft's redshift interval is 0.02 <= z < 0.10 in four
bins of width 0.02. The fixed sample is all objects passing the final frozen
cuts; there is no optional stopping.

The proposed null ensemble comprises 10,000 FastPM mock surveys at AbacusSummit
c000, derived from master seed 20261203, calibrated on phases ph000-ph019 and
validated on held-out phases ph020-ph024. Record the full seed derivation,
catalog releases, selection function, measurement model, and fallback
resampling unit before unblinding. The current software helper derives each
named stream as the unsigned 64-bit BLAKE2b digest of
`f"{master_seed}:{label}"`; include this exact serialization and labels in the
archived seed plan if it is adopted.

### Measures and analysis

`H` is `(N_R - N_L) / (N_R + N_L)`. The draft defines R as Z-wise and L as
S-wise in north-up/east-left orientation; mirrored cutouts must be corrected
before classification, and a mirror-flip rerun must yield `-H`.

`B` is the minimum fitted logarithmic slope `d ln(n_gal) / d ln(r)` over the
frozen radial interval. The profile estimator and group-selection rule remain
to be specified.

`Q_s` is not included here as a final operational definition because the draft
contains incompatible estimands, nulls, and magnitude thresholds; resolve
items 1-3 above and then replace this paragraph with the exact formula and
per-mock calculation.

For each statistic, calculate the plus-one empirical p-value using its
preregistered tail. Apply Holm-Bonferroni across H1-H3 at family-wise alpha
0.01. A claim of support also requires the frozen smallest effect of interest
and validity checks. Report all three outcomes regardless of significance;
log deviations with date, reason, and administrative/technical/scientific
classification.

### Blinding and interpretation

Freeze and hash the full pipeline before computing statistics on the target
survey. Validate on mocks and scrambled inputs first; archive the validation
report before unblinding. Confirm that no target-catalog `H`, `B`, or `Q_s`
statistic has been examined before making the OSF prior-analysis declaration.
A significant result is evidence only for a discrepancy relative to the
specified and validated mock null; it does not by itself establish a physical
secretion mechanism or validate the broader framework.

## Implementation boundary

The `cold_fold_signatures` package contains only deterministic statistic and
inference primitives. It does not choose catalogs, clean data, fit `B`
profiles, generate mocks, estimate observational errors, or validate null
adequacy. Those remain preregistration and scientific-method decisions, not
software defaults.

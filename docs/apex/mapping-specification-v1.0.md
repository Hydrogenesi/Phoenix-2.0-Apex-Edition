# Mapping Specification (M-SPEC) v1.0

**Status:** Governance baseline for cross-domain mapping review  
**Scope:** Mapping proposals submitted for Phoenix review  
**Version:** 1.0

## 1. Purpose and authority

M-SPEC defines the minimum information and validation criteria required for a cross-domain mapping to be eligible for review. It gives the review process a shared object and a consistent eligibility gate.

**M-SPEC does not determine whether a mapping is correct. It determines only whether the mapping is sufficiently specified to be reviewed.** Passing M-SPEC is not evidence for the mapping, a reviewer conclusion, a score, or a promotion decision. The specification itself must never be treated as evidence supporting a mapping.

A complete mapping may fail review. An incomplete mapping must not proceed to reviewer scoring.

## 2. Definition of a mapping

A **mapping** is a versioned proposal that relates identified entities, structures, processes, or relationships in one domain to identified entities, structures, processes, or relationships in another domain, and states what is claimed to correspond, what is preserved, what differs, and what consequences can be examined.

A mapping is not merely a shared label, metaphor, or vocabulary substitution. Similar terminology alone is insufficient to establish a correspondence.

## 3. Required mapping record

Before eligibility screening, each mapping record must identify:

- **Mapping ID** — a stable identifier, such as `M-001`.
- **Version** — the exact version submitted, such as `1.0`.
- **Plate or source artifact** — a stable reference to the material from which the mapping is proposed.
- **Source domain and entities** — the source-side concepts or structures being mapped.
- **Target domain and entities** — the target-side concepts or structures being mapped.
- **Proposed correspondence** — the claimed relationship between source and target, stated explicitly.
- **Preservation claims** — the relationships, ordering, and functions claimed to remain invariant.
- **Evidence and provenance** — references and locations sufficient for reviewers to inspect the cited material. These are submitted as mapping context, not accepted as proof by virtue of passing M-SPEC.
- **Scope, assumptions, and limitations** — conditions under which the mapping is proposed to apply, including known gaps and counterexamples.
- **Testable consequences** — explicit observations, outputs, or implications that reviewers can examine.
- **Failure conditions** — explicit observations or conditions that would count against, limit, or require revision of the mapping.
- **Review protocol reference** — the applicable Reviewer Scoring Guide (RSG) version and instructions that independent reviewers will use.
- **Revision history** — links to prior versions and a concise account of what changed.

Each version is a separate review object. Eligibility, reviews, scores, agreement, findings, and decisions must be keyed by **Mapping ID + Version**. Reviews of earlier versions must not be silently combined with a current version.

## 4. Eligibility criteria

The eligibility screen checks whether the submitted record is complete and sufficiently specified for reviewers to assess. It does not evaluate whether the proposed correspondence is correct or persuasive.

The screener records **Pass** or **Fail** for each criterion and cites the relevant part of the submitted mapping record. A criterion passes only when the required information is explicitly present and inspectable. Do not infer missing information.

| Criterion | Pass condition | Eligibility check |
|---|---|---|
| **Structural Preservation** | The record identifies the relevant elements and relationships in both domains and states which relationships are claimed to be preserved. | Can a reviewer locate the source and target structures and the stated relationship claims? |
| **Sequence Preservation** | Where order, stages, or dependencies are part of the proposal, the record states them and identifies the claimed ordering. If sequence is not applicable, it explicitly says so and explains why. | Is ordering specified where relevant, or is non-applicability explicitly justified? |
| **Functional Preservation** | The record states the proposed roles or functions of the mapped elements and identifies claimed similarities and differences. | Are the roles and claimed correspondence described sufficiently for later assessment? |
| **Non-Triviality** | The record states a claim beyond shared vocabulary, analogy, or renaming and identifies what structural, functional, or explanatory content is proposed. | Is there a substantive proposition for reviewers to assess beyond matching labels? This is an eligibility check, not acceptance of that proposition. |
| **Reproducibility** | The exact mapping version is frozen and the review protocol gives independent reviewers the same materials, instructions, and response fields. | Can multiple reviewers independently assess the same version under the same stated procedure? This checks review setup, not whether reviewers actually converge. |
| **Testability** | The record states at least one explicit consequence and how it can be inspected or tested. | Is there a concrete consequence that a reviewer can evaluate? Its truth or result is not decided at eligibility screening. |
| **Failure Definition** | The record states explicit conditions or evidence that would count against, limit, or require revision of the proposal. | Can reviewers identify in advance what result would count against the mapping or narrow its scope? |

### Minimum eligibility rule

A mapping is **Eligible for Review** only when **all 7 of 7 criteria pass** for the same Mapping ID + Version.

- **7/7 Pass:** `Eligible for Review`. The mapping may proceed to the RSG review protocol and scoring.
- **Fewer than 7 Pass:** `In Review — Not Eligible`. Return the record for completion or clarification. Do not begin reviewer scoring or include it in score, agreement, or health-score aggregation.
- **Missing or ambiguous information:** Mark the relevant criterion Fail for the eligibility screen, identify the missing information, and preserve the explanation. The submitter may revise and resubmit as a new version.

This gate assesses readiness only. A 7/7 result is not a finding that any mapping claim is supported, reproducible in outcome, or true.

## 5. Reviewer Scoring Guide (RSG) v1.0

The RSG applies only after a mapping version passes the M-SPEC eligibility gate. It governs substantive, independent reviewer assessment; it does not change the eligibility result or convert eligibility into evidence.

### Review protocol

1. **Confirm eligibility and freeze the object.** Verify the recorded 7/7 M-SPEC screen, Mapping ID, version, source artifact, and review packet. Reviewers assess the same frozen version. A material change requires a new version and a new eligibility screen.
2. **Review independently first.** Each reviewer records their own criterion-level judgments, score, conclusion, evidence references, and criticism before comparing assessments with other reviewers.
3. **Assess the mapping claims.** Evaluate whether the stated correspondences and preservation claims are supported by the cited material and consequences. Do not treat the M-SPEC eligibility result as supporting evidence.
4. **Record score and conclusion separately.** Use the audit workbook's configured score maximum and scoring rubric. Record the reviewer's conclusion separately from the numeric score. M-SPEC's 7/7 gate is not a score and does not predetermine a conclusion.
5. **Preserve criticism.** Record counterexamples, limitations, missing support, and dissent in the Review Log. Averages must not erase individual failure conclusions or criticism; qualifying records remain available through Critical Findings under the workbook rules.
6. **Measure reviewer convergence.** After independent reviews are recorded, calculate reviewer count, score summary, agreement, failure count, and health measures by Mapping ID + Version. Reproducibility or convergence is an audit outcome measured from reviewer results; it is not established by the M-SPEC eligibility screen.
7. **Report distinct stages and outcomes.** Report eligibility, reviewer findings, scores, agreement, failures, and human decision separately. Do not treat a high average, agreement level, or eligibility result as proof of truth.
8. **Version revisions.** Preserve prior versions, eligibility records, reviews, findings, and decisions. A revision receives a new version identifier and proceeds through eligibility and review independently; do not overwrite or merge prior audit records into the new version.

### Required reviewer record

For each substantive review, retain at minimum:

- Mapping ID and version
- Reviewer identifier and review date
- Reference to the passed M-SPEC eligibility record and RSG version
- Assessment of the mapping claims with rationales and evidence references
- Numeric score using the configured workbook rubric
- Conclusion
- Failure count, where applicable
- Criticism, limitations, and counterexamples
- References to the reviewed plate/source and relevant test results

For the eligibility screen, retain the screener, date, Mapping ID + Version, each of the seven Pass/Fail results, rationale/evidence location, and the eligibility outcome. Eligibility records are not reviewer scores.

The workbook remains the source of truth for configured scoring, agreement thresholds, and critical-finding thresholds. M-SPEC introduces no hidden weights or scoring constants.

## 6. Decision workflow and status separation

The process has distinct stages. Passing one stage does not imply passing a later stage:

```text
Plate
  ↓
Mapping (specific version)
  ↓
M-SPEC eligibility screen
  ↓
Eligible for Review (7/7 only)
  ↓
Reviewer Guide (RSG) — independent assessment
  ↓
Audit Workbook — scores, agreement, failures, and findings measured
  ↓
Human Decision — Promoted / Retained / Failed / Retired
  ↓
Revision and Version History
```

- **M-SPEC:** Determines eligibility to begin substantive review; it does not determine correctness.
- **RSG:** Defines how eligible mappings are reviewed consistently.
- **Audit Workbook:** Measures recorded reviewer outcomes; it does not decide truth or make a promotion decision automatically.
- **Human Decision:** A responsible human decision-maker records the disposition and rationale, considering the full audit trail, minority criticism, and applicable governance rules.

Use `In Review — Not Eligible` for a mapping that has not passed the M-SPEC gate. After eligibility, the substantive review and final disposition are recorded as separate states. A mapping may be promoted, retained without promotion, failed, or retired only by an explicit human decision with a recorded rationale; none of those statuses is assigned automatically by M-SPEC.

## 7. Audit principle and traceability

The audit process measures **reproducibility, convergence, and stability of review outcomes**. It does not measure truth. The audit trail must allow a reviewer to trace:

```text
Plate
  ↓
Mapping
  ↓
M-SPEC Eligibility
  ↓
Review
  ↓
Criticism and Findings
  ↓
Human Decision
  ↓
Revision
  ↓
Version History
```

The specification is a shared procedure, not evidence for the mapping. Every conclusion must remain traceable to the exact reviewed version, source material, reviewer record, and criticism.

## 8. Relationship to the Apex Engine Audit Schema

M-SPEC governs the eligibility and review process for cross-domain mapping proposals. It complements, and does not replace, the [Apex Engine Audit Schema](./apex-engine-audit-schema.md), which defines engine and integration audit criteria. Where a mapping is cited in an engine audit, cite the Mapping ID and exact version. An M-SPEC eligibility pass is not proof that the mapping or engine claim is correct.

## 9. Version history

| Version | Status | Change |
|---|---|---|
| 1.0 | Initial | Defines the mapping record, seven eligibility criteria, 7/7 eligibility gate, RSG protocol, distinct audit and human decision stages, and versioned traceability. |

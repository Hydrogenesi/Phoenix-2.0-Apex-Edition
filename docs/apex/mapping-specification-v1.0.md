# Mapping Specification (M-SPEC) v1.0

**Status:** Governance baseline for cross-domain mapping review  
**Scope:** Mapping proposals submitted for Phoenix review  
**Version:** 1.0

## 1. Purpose

M-SPEC defines the minimum information and validation criteria required for a cross-domain mapping to be reviewed consistently. It gives reviewers a shared definition of a mapping and a common protocol for recording evidence, criticism, and conclusions.

M-SPEC validation establishes that a mapping is sufficiently specified and testable for review. It does **not** establish that the mapping is true, scientifically confirmed, or supported by consensus.

## 2. Definition of a mapping

A **mapping** is a versioned, evidence-linked proposal that relates identified entities, structures, processes, or relationships in one domain to identified entities, structures, processes, or relationships in another domain, and states what is preserved, what differs, and what observable or otherwise explicit consequences follow from the proposed correspondence.

A mapping is not merely a shared label, metaphor, or vocabulary substitution. Similar terminology alone is insufficient evidence of correspondence.

## 3. Required mapping record

Before review, each mapping record must identify:

- **Mapping ID** — a stable identifier, such as `M-001`.
- **Version** — the specific version under review, such as `1.0`.
- **Plate or source artifact** — a stable reference to the material from which the mapping is proposed.
- **Source domain and entities** — the source-side concepts or structures being mapped.
- **Target domain and entities** — the target-side concepts or structures being mapped.
- **Proposed correspondence** — the claimed relationship between source and target, stated explicitly.
- **Preservation claims** — the relationships, ordering, and functions claimed to remain invariant.
- **Evidence and provenance** — references supporting the proposal, with enough detail for a reviewer to locate and inspect them.
- **Scope, assumptions, and limitations** — conditions under which the mapping is claimed to apply, including known gaps and counterexamples.
- **Testable consequences** — explicit observations, outputs, or implications that follow if the mapping is useful or applicable.
- **Failure conditions** — explicit observations or conditions that count against, invalidate, or limit the mapping.
- **Revision history** — links to prior versions and a concise account of what changed.

Each version is a separate audit object. Aggregation and review history must be keyed by **Mapping ID + Version**; reviews of earlier versions must not be silently combined with the current version.

## 4. Valid mapping criteria

Reviewers assess each criterion as **Pass** or **Fail**, record evidence and rationale, and identify any limitations. A criterion passes only when the mapping record makes the condition inspectable; an assertion without supporting detail is not sufficient.

| Criterion | Pass condition | Reviewer check |
|---|---|---|
| **Structural Preservation** | The mapping identifies the relevant elements and relationships in both domains and explains which relationships are preserved. | Can a reviewer trace the claimed source relationships to corresponding target relationships without relying on labels alone? |
| **Sequence Preservation** | Where order, stages, or dependencies are part of the claim, the mapping states them and preserves their order. If sequence is not applicable, the record explicitly explains why. | Does the proposed correspondence preserve the stated ordering and dependencies, or document why no sequence claim applies? |
| **Functional Preservation** | The mapped elements’ roles or functions are stated, and the proposed correspondence explains how those roles are retained or where they differ. | Is the same stated role performed, or are differences and limits made explicit? |
| **Non-Triviality** | The mapping makes a claim beyond shared vocabulary, analogy, or renaming and identifies what structural, functional, or explanatory content the correspondence adds. | Would the proposal still make a testable, informative claim if its labels were replaced with neutral identifiers? |
| **Reproducibility** | Independent reviewers apply the same version and review protocol, and agreement meets the reproducibility threshold configured in the audit workbook. | Are reviewer conclusions recorded independently and does the version-specific agreement meet `Settings!B2`? |
| **Testability** | The mapping states at least one explicit consequence and how a reviewer could inspect or test it. | Is there a defined observation, output, or implication that could be checked, rather than only a general resemblance? |
| **Failure Definition** | The mapping states explicit conditions or evidence that would count against it, invalidate it, or require its scope to be narrowed. | Could a reviewer identify in advance what result would constitute a failure or limitation? |

### Minimum validity rule

A mapping meets the M-SPEC v1.0 minimum-validity threshold only when **all 7 of 7 criteria pass** for the same Mapping ID + Version.

- **7/7 Pass:** M-SPEC-valid for review outcome reporting. This is not a determination of truth.
- **Fewer than 7 Pass:** **In Review**. It is not M-SPEC-valid and must not be reported as supported under this specification.
- **Insufficient evidence or an unresolved criterion:** Record the criterion as Fail for the current review, explain what is missing, and retain the criticism. The mapping may be revised and resubmitted as a new version.

M-SPEC validity and reviewer support are separate outcomes. Passing the seven criteria does not itself produce a supported conclusion; reviewer scoring, agreement, failures, and criticism remain visible in the audit log.

## 5. Reviewer Scoring Guide (RSG) v1.0

### Review protocol

1. **Freeze the review object.** Confirm the Mapping ID, version, source artifact, and review packet. Reviewers must assess the same version; a material change requires a new version and a new review object.
2. **Review independently first.** Each reviewer records their own criterion-level Pass/Fail judgments, score, conclusion, evidence, and criticism before comparing assessments with other reviewers.
3. **Assess all seven criteria.** For each criterion, record the judgment, a concise rationale, and a traceable evidence reference. Do not infer a pass from another criterion’s result.
4. **Record score and conclusion separately.** Use the audit workbook’s configured score maximum and scoring rubric. Record the reviewer’s conclusion (including Fail where applicable) separately from the numeric score. M-SPEC’s 7/7 gate is not a replacement for the reviewer score.
5. **Preserve criticism.** Record counterexamples, limitations, missing evidence, and dissent in the Review Log. Averages must not erase individual failure conclusions or criticism; qualifying records must remain available through Critical Findings under the workbook rules.
6. **Aggregate by version.** Calculate reviewer count, score summary, agreement, failure count, and health measures using Mapping ID + Version only. Derive reproducibility from agreement using the configured workbook thresholds, not from score.
7. **Report without overclaiming.** Report M-SPEC criterion status, score, agreement, failures, and conclusion as distinct fields. Do not treat a high average score or M-SPEC eligibility as proof of truth.
8. **Version revisions.** Preserve prior versions and their reviews. A revision receives a new version identifier and is reviewed independently; do not overwrite or merge prior audit records into the new version.

### Required reviewer record

For each review, retain at minimum:

- Mapping ID and version
- Reviewer identifier and review date
- Seven criterion judgments with rationales and evidence references
- Numeric score using the configured workbook rubric
- Conclusion
- Failure count, where applicable
- Criticism, limitations, and counterexamples
- References to the reviewed plate/source and any relevant test results

The workbook remains the source of truth for configured scoring and agreement thresholds. M-SPEC does not introduce hidden weights or additional scoring constants.

## 6. Audit trail and interpretation

The audit trail must preserve the relationship:

```text
Plate
  ↓
Mapping
  ↓
M-SPEC Validation
  ↓
Reviewer Scoring
  ↓
Audit Log
  ↓
Criticism and Findings
  ↓
Revision
  ↓
Version History
```

The audit measures **reproducibility, convergence, and stability** of reviewer assessments. It does not measure truth. Reviewers must be able to trace every conclusion to the reviewed version, evidence, and recorded criticism.

## 7. Relationship to the Apex Engine Audit Schema

M-SPEC governs the definition and reviewability of cross-domain mapping proposals. It complements, and does not replace, the [Apex Engine Audit Schema](./apex-engine-audit-schema.md), which defines engine and integration audit criteria. Where a mapping is used as evidence in an engine audit, cite the Mapping ID and exact version; do not treat an M-SPEC pass as proof that an engine claim is correct.

## 8. Version history

| Version | Status | Change |
|---|---|---|
| 1.0 | Initial | Defines the mapping record, seven validity criteria, minimum-validity rule, and reviewer protocol. |

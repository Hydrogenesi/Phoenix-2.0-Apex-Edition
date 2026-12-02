# TCL v1.0 — Traceability Checklist

**Artifact ID:** TCL-1.0  
**Status:** Governance baseline  
**Purpose:** Verify that an independent reviewer can trace every conclusion to its evidence and every decision to its justification.

This checklist verifies traceability. It does **not** determine support, certification, validity, or truth.

## 1. Traceability metadata and scope

A TCL run must declare exactly one primary scope. Higher-level audits may include lower-level artifacts, but must state their coverage and exclusions.

| Scope Type | Scope Description | Typical Use |
|---|---|---|
| **Mapping Version** | One mapping version and its associated eligibility record, reviews, review-log entries, metrics, findings, and decisions. | **Default and primary scope** for day-to-day mapping review. |
| **Plate Release** | One identified plate release and all in-scope mappings, reviews, findings, metrics, and decisions associated with it. | Plate-level certification or release review. |
| **Release / Wheel** | One identified Origin Wheel, Apex Wheel, repository release, or release candidate and its declared artifact set. | Major review milestones. |
| **Governance Stack** | The specified versions of governance artifacts, tooling, workflows, and representative audit records, with coverage and exclusions declared. | Periodic meta-audit of the review system. |

**Default policy:** Use **Mapping Version** as the authoritative default scope. Use Plate Release and Release / Wheel for higher-level audits when requested. Conduct Governance Stack audits periodically. A broader scope does not automatically imply that every artifact in the repository was examined; list the actual scope and exclusions.

| Field | Value |
|---|---|
| Checklist Version | TCL v1.0 |
| Audit Scope Type | Mapping Version / Plate Release / Release or Wheel / Governance Stack |
| Audit Scope ID | |
| Audit Scope Version | |
| Audit Date | |
| Auditor | |
| Traceability Result | Pass / Fail |
| Scope Coverage and Exclusions | |

For a Mapping Version audit, identify both Mapping ID and version (for example, `MAP-M-001`, `1.1`). For other scopes, identify the release, plate, or governance-stack baseline and its immutable version/commit/tag references.

## 2. Repository-wide Artifact ID Registry

Assign each artifact a stable, unique ID. IDs are identifiers, not evidence or approval. Do not reuse an ID for a different artifact. A revision retains its lineage and receives a version/update record consistent with the relevant artifact policy.

| Artifact Type | Prefix / Convention | Example |
|---|---|---|
| Plate | `PLT-<domain>-<number>` | `PLT-O-04` |
| Mapping | `MAP-<mapping-number>` | `MAP-M-001` |
| Review | `REV-<year>-<number>` | `REV-2026-0001` |
| Review Log Entry | `RLE-<year>-<number>` | `RLE-2026-0042` |
| Critical Finding | `CFD-<number>` | `CFD-0007` |
| Governance Decision | `GDN-<year>-<number>` | `GDN-2026-0012` |
| M-SPEC version | `MSP-<version>` | `MSP-1.0` |
| RSG version | `RSG-<version>` | `RSG-1.0` |
| RLS version | `RLS-<version>` | `RLS-1.0` |
| AWS version | `AWS-<version>` | `AWS-1.1` |
| CVA version | `CVA-<version>` | `CVA-1.0` |
| TCL version | `TCL-<version>` | `TCL-1.0` |

`REV` identifies a reviewer assessment; `RLE` identifies its immutable Review Log record. Link both where applicable. This distinguishes the review event from its authoritative stored record.

### 2.1 Version link record

Complete these fields wherever they apply. Use `N/A` with a reason where a relationship does not apply; do not leave lineage ambiguous.

```text
Artifact ID:
Artifact Version:

Previous Version ID:
Previous Version:

Supersedes:
Superseded By:

Related Reviews:
Related Decisions:

Source Commit:
Source Tag:
```

Record exact versions, commit SHAs, and tags where available. A mutable branch name alone is not an immutable source reference.

## 3. Version Link Registry

Record the exact artifact versions and identifiers used for this audit.

| Artifact | Version | Identifier / Commit / Tag |
|---|---|---|
| Plate | | |
| Mapping | | |
| M-SPEC | | |
| JSON Schema | | |
| CVA | | |
| RSG | | |
| RLS | | |
| AWS | | |
| Review Log | | |
| Workbook | | |
| Governance Decision | | |

## 4. Checklist results

For each section, record Pass or Fail and link evidence for the check. A failed or unverified item must not be silently treated as passed. Mark items outside the declared scope as `N/A` with a reason; do not count them as passed. A section passes only when every applicable item passes and every N/A is justified.

### A. Claim Traceability

**Governing artifacts:** Plate, Mapping, M-SPEC

- [ ] Each claim references a source plate or artifact.
- [ ] Source identifiers are recorded.
- [ ] Source versions are recorded.
- [ ] Claim-to-source links are reproducible by an independent reviewer.

**Result:** Pass / Fail  
**Evidence / notes:**

### B. Review Traceability

**Governing artifacts:** RSG, RLS

- [ ] Each review references an exact Mapping ID.
- [ ] Each review references an exact Mapping Version.
- [ ] Reviewer identity or classification is recorded according to the applicable privacy rules.
- [ ] Review date is recorded.
- [ ] Reviewer conclusion is recorded.
- [ ] Criticism is recorded.
- [ ] Review ID and corresponding Review Log Entry ID are linked where applicable.

**Result:** Pass / Fail  
**Evidence / notes:**

### C. Validation Traceability

**Governing artifacts:** M-SPEC, JSON Schema, CVA

- [ ] M-SPEC eligibility result is recorded for the exact Mapping ID + Version.
- [ ] Schema validation result and schema version are recorded.
- [ ] CI validation result, workflow run, and source commit are recorded.
- [ ] Eligibility, structural validity, repository integrity, and substantive review outcomes remain distinguishable.

**Result:** Pass / Fail  
**Evidence / notes:**

### D. Evidence Traceability

**Governing artifacts:** Mapping, RLS

- [ ] Evidence sources are recorded.
- [ ] Provenance is recorded.
- [ ] Assumptions are recorded.
- [ ] Failure conditions are recorded.
- [ ] Supporting observations trace to the relevant review records.

**Result:** Pass / Fail  
**Evidence / notes:**

### E. Metrics Traceability

**Governing artifacts:** AWS, RLS

- [ ] Summary metrics trace to Review Log entries.
- [ ] Average scores are reproducible from the recorded population.
- [ ] Agreement calculations are reproducible from the recorded population.
- [ ] Fail-vote counts are reproducible.
- [ ] Health scores are reproducible from documented inputs and formulas.
- [ ] Reproducibility flags are reproducible from documented thresholds.
- [ ] Aggregation is scoped to the exact Mapping ID + Version.

**Result:** Pass / Fail  
**Evidence / notes:**

### F. Critical Findings Traceability

**Governing artifacts:** AWS, RLS

- [ ] Minority criticism is preserved.
- [ ] Failure findings are preserved.
- [ ] Source reviews and Review Log entries are identifiable.
- [ ] Inclusion criteria and applicable threshold versions are documented.

**Result:** Pass / Fail  
**Evidence / notes:**

### G. Governance Traceability

**Governing artifacts:** Governance Decisions, AWS, RLS

- [ ] Decision owner is recorded.
- [ ] Decision date is recorded.
- [ ] Decision rationale is recorded.
- [ ] Evidence and metrics considered are recorded.
- [ ] Critical findings and dissent considered are recorded.
- [ ] Final disposition is recorded.
- [ ] Decision links to the exact Mapping ID + Version and relevant audit records.

**Result:** Pass / Fail  
**Evidence / notes:**

### H. Revision Traceability

**Governing artifacts:** Plate, Mapping, RLS, AWS

- [ ] Prior versions are preserved.
- [ ] Version lineage is documented.
- [ ] Prior reviews are accessible.
- [ ] Prior decisions are accessible.
- [ ] Cross-version links are preserved without mixing metrics across versions.

**Result:** Pass / Fail  
**Evidence / notes:**

### I. Authority Separation Verification

**Governing artifacts:** Authority Separation Doctrine, CVA, M-SPEC, RSG, AWS

- [ ] M-SPEC is used only to determine review eligibility.
- [ ] Schema validation is used only to determine structural validity.
- [ ] CI results are used only to report integrity validation.
- [ ] Metrics are used only to report measurements.
- [ ] Governance decisions are made by the assigned human authority.
- [ ] No layer is relied upon to exercise authority it does not possess.

**Result:** Pass / Fail  
**Evidence / notes:**

## 5. Final audit question

Can an independent reviewer trace the following using only documented records and version-linked artifacts within the declared scope?

```text
Decision
  → Metrics
  → Reviews and Review Log Entries
  → Mapping + Version
  → Plate
  → Evidence
```

- [ ] Yes
- [ ] No

## 6. Final determination

**Traceability Status:** Pass / Fail

A TCL Pass means the traceability requirements applicable to the declared scope were verified. It does not mean the mapping is supported, certified, valid, or true. An unverified, missing, or ambiguous in-scope link is a Fail.

**Auditor notes:**



## 7. Worked example — illustrative only

The identifiers and values below demonstrate link structure only. They are not repository findings, endorsements, or evidence that these records exist. Replace them with actual records before using the example in an audit.

### Sample traceability chain

- **Governance Decision:** `GDN-2026-0012` — Retain for Further Review
- **Mapping:** `MAP-M-001`, version `1.1`
- **Supporting metrics:** Health Score `48.0`; Agreement `66.7%` (must link to the workbook output and formula/configuration version)
- **Supporting reviews:** `REV-2026-0004`, `REV-2026-0005`, `REV-2026-0006`
- **Review Log entries:** corresponding `RLE-2026-0044`, `RLE-2026-0045`, `RLE-2026-0046`
- **Critical Finding:** `CFD-0003` — independent reviewer could not reproduce correspondence
- **Source Plate:** `PLT-O-01` — Origin
- **Evidence:** the cited Review Log entries and their source references
- **Traceability Status:** Pass, only if an independent auditor verifies every link above against the actual records

A traceability Pass means the chain is inspectable. It does not mean the mapping is supported, certified, valid, or true.

## 8. Compact README text

```markdown
## Traceability

Every claim, review, metric, finding, and decision must be traceable.

Required path:

Plate → Mapping → Review → Review Log → Metrics → Governance Decision

Each artifact must have a stable ID, version, source reference, and audit trail.
Traceability demonstrates provenance; it does not demonstrate support,
certification, validity, or truth.

See [TCL v1.0](docs/apex/traceability-checklist-v1.0.md).
```

## 9. Governance artifact mapping

| TCL Section | Governing artifacts |
|---|---|
| Claim Traceability | Plate, Mapping, M-SPEC |
| Review Traceability | RSG, RLS |
| Validation Traceability | M-SPEC, JSON Schema, CVA |
| Evidence Traceability | Mapping, RLS |
| Metrics Traceability | AWS, RLS |
| Critical Findings Traceability | AWS, RLS |
| Governance Traceability | Decisions, AWS, RLS |
| Revision Traceability | Plate, Mapping, RLS, AWS |
| Authority Verification | Authority Separation Doctrine, CVA, M-SPEC, RSG, AWS |

## 10. Version history

| Version | Status | Change |
|---|---|---|
| TCL-1.0 | Initial | Defines stable artifact IDs, scope levels and default policy, version links, traceability checks, authority separation verification, and an illustrative worked chain. |

# TCL v1.0 — Traceability Checklist

## Purpose

The Traceability Checklist (TCL) verifies that an independent reviewer can trace every conclusion to its evidence and every decision to its justification.

TCL evaluates traceability.

TCL does **not** evaluate support, certification, validity, or truth.

---

## Governance Principle

> **No layer inherits the authority of the next.**

Traceability demonstrates provenance. Traceability does not demonstrate correctness.

No artifact, metric, workflow, schema, or automation step may be used as a substitute for evidence or governance judgment.

---

## Audit Metadata

| Field | Value |
|---|---|
| Checklist ID | TCL-1.0 |
| Audit ID | AUD-_____ |
| Auditor ID | AUT-_____ |
| Audit Date | YYYY-MM-DD |
| Scope Type | Mapping Version / Plate Release / Release or Wheel / Governance Stack |
| Scope ID | _____ |
| Scope Version | _____ |
| Parent Scope ID and Version (if applicable) | _____ |
| Included Child Scope IDs and Versions | _____ |
| Scope Coverage and Exclusions | _____ |
| Final Status | PASS / FAIL |

### Scope Policy

The **default and primary scope** is one Mapping ID + Version. Use the higher-level scopes below when the audit purpose requires them, and state actual coverage and exclusions.

| Scope Level | Scope | Typical Use |
|---|---|---|
| Primary | Mapping Version | Reviewer evaluations, audit workbook metrics, Critical Findings, and mapping-level promotion/retention/failure decisions. Example: `MAP-M-001` v`1.1`. |
| Secondary | Plate Release | Plate-level certification, dependency review, and plate retirement decisions. Example: `PLT-O-04` v`2.3`. |
| Tertiary | Release / Wheel | Origin Wheel releases, Apex Wheel releases, repository milestones. Example: `Origin Wheel RC1`. |
| Quaternary | Governance Stack | Meta-audits of the audit system, governance reviews, and process validation. Example: `Governance Audit 2027-Q1`. |

### Scope Inheritance Rules

```text
Governance Stack
       ↑
Release / Wheel
       ↑
Plate Release
       ↑
Mapping Version
```

A parent scope may aggregate and trace evidence from child scopes. A child scope never inherits conclusions, certification, or authority from its parent. Evidence can be traced upward; authority is never inherited.

1. A mapping inherits context, not certification. A certified plate does not imply that an individual mapping is certified.
2. A plate may consider mapping evidence, but does not inherit mapping conclusions automatically. Supported mappings do not by themselves establish that a plate is supported or certified.
3. A release or wheel may consider plate evidence, but does not inherit plate certification automatically. The release decision must be recorded for the release scope itself.
4. A Governance Stack audit may trace and aggregate lower-scope evidence, but does not alter historical decisions. Any change to a prior disposition requires a separately recorded human decision.
5. Traceability is inherited upward; authority is not inherited across scope boundaries.

---

## Stable Artifact IDs

All traceable artifacts shall have a stable identifier. IDs identify records; they do not constitute evidence, approval, or a decision. Never reuse an ID for a different object. Preserve prior records and lineage when an artifact is revised.

| Artifact Type | Prefix / Convention | Example |
|---|---|---|
| Plate | `PLT-<domain>-<number>` | `PLT-O-04` |
| Mapping | `MAP-<mapping-number>` | `MAP-M-001` |
| Review | `REV-<year>-<number>` | `REV-2026-0001` |
| Review Log Entry | `RLE-<year>-<number>` | `RLE-2026-0042` |
| Critical Finding | `CFD-<number>` | `CFD-0007` |
| Governance Decision | `GDN-<year>-<number>` | `GDN-2026-0012` |
| Audit Run | `AUD-<year>-<number>` | `AUD-2026-001` |
| Auditor | `AUT-<number>` | `AUT-001` |
| M-SPEC version | `MSP-<version>` | `MSP-1.0` |
| RSG version | `RSG-<version>` | `RSG-1.0` |
| RLS version | `RLS-<version>` | `RLS-1.0` |
| AWS version | `AWS-<version>` | `AWS-1.1` |
| CVA version | `CVA-<version>` | `CVA-1.0` |
| TCL version | `TCL-<version>` | `TCL-1.0` |

`REV` identifies a reviewer assessment; `RLE` identifies its immutable Review Log record. Link both where applicable. Artifact versions, source commits, and tags must be recorded where relevant. A mutable branch name alone is not an immutable source reference.

### Artifact Version Links

| Artifact | ID | Version | Commit / Tag / Immutable Reference |
|---|---|---|---|
| Plate | | | |
| Mapping | | | |
| M-SPEC | | | |
| JSON Schema | | | |
| CVA | | | |
| RSG | | | |
| RLS | | | |
| Review Log | | | |
| AWS | | | |
| Workbook | | | |
| Governance Decision | | | |

For each artifact where applicable, record:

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

---

## Scope Inheritance Verification

**Governing artifacts:** Authority Separation Doctrine, AWS, RLS

### Checks

- [ ] Scope Type recorded.
- [ ] Scope ID recorded.
- [ ] Scope Version recorded.
- [ ] Parent scope documented, if applicable.
- [ ] Included child artifacts/scopes documented.
- [ ] Scope coverage and exclusions documented.
- [ ] Traceability preserved across declared scope boundaries.
- [ ] No child conclusion or certification inferred from a parent.
- [ ] No parent conclusion or certification inferred automatically from child outcomes.
- [ ] Decision authority identified for this scope; authority is not inherited.

**Pass criteria:** All applicable checks are complete; N/A entries have a reason.  
**Fail criteria:** Any required scope link, boundary, coverage statement, or authority assignment is missing or ambiguous.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Claim Traceability

**Governing artifacts:** Plate, Mapping, M-SPEC

### Checks

- [ ] Claim linked to source artifact.
- [ ] Source ID recorded.
- [ ] Source Version recorded.
- [ ] Claim-to-source link is reproducible by an independent reviewer.

**Pass criteria:** Every audited claim resolves to a versioned source artifact.  
**Fail criteria:** Any in-scope claim lacks a traceable source.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Review Traceability

**Governing artifacts:** RSG, RLS

### Checks

- [ ] Review ID recorded.
- [ ] Mapping ID recorded.
- [ ] Mapping Version recorded.
- [ ] Reviewer ID or permitted classification recorded.
- [ ] Review Date recorded.
- [ ] Conclusion recorded.
- [ ] Criticism recorded.
- [ ] Corresponding Review Log Entry ID linked.

**Pass criteria:** Every in-scope review is uniquely identifiable, tied to the exact mapping version, and reproducible from its recorded materials and protocol.  
**Fail criteria:** Required IDs, version, date, conclusion, criticism, or source record link is missing; or the review object cannot be identified.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Validation Traceability

**Governing artifacts:** M-SPEC, JSON Schema, CVA

### Checks

- [ ] M-SPEC eligibility result recorded for the exact Mapping ID + Version.
- [ ] Schema validation result and schema version recorded.
- [ ] CI validation result, workflow run, and source commit recorded.
- [ ] Validation records remain distinguishable from substantive review outcomes.

**Pass criteria:** Validation history is complete for the declared scope and separate from reviewer outcomes.  
**Fail criteria:** A required result or version is missing, or validation and review outcomes cannot be distinguished.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Evidence Traceability

**Governing artifacts:** Mapping, Review Log

### Checks

- [ ] Evidence source recorded.
- [ ] Provenance recorded.
- [ ] Assumptions recorded.
- [ ] Failure conditions recorded.
- [ ] Evidence and supporting observations linked to review records.

**Pass criteria:** Every evidentiary claim in scope has documented provenance and a reproducible source link.  
**Fail criteria:** Evidence lacks provenance, source linkage, or the required contextual record.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Metrics Traceability

**Governing artifacts:** AWS, RLS

### Checks

- [ ] Average Score reproducible from Review Log entries.
- [ ] Agreement reproducible from the recorded review population.
- [ ] Fail Votes reproducible.
- [ ] Health Score reproducible from documented formula, inputs, and configuration version.
- [ ] Reproducibility Flag reproducible from documented thresholds.
- [ ] Aggregation is keyed to the exact Mapping ID + Version; broader aggregates identify included child scopes.

**Pass criteria:** Metrics regenerate from the in-scope Review Log records under the documented AWS version.  
**Fail criteria:** Any reported metric cannot be independently regenerated or its population/configuration is ambiguous.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Critical Findings Traceability

**Governing artifacts:** AWS, RLS

### Checks

- [ ] Critical Finding ID recorded.
- [ ] Source Review ID and Review Log Entry ID recorded.
- [ ] Inclusion criterion and threshold/configuration version recorded.
- [ ] Criticism and relevant failure detail preserved.

**Pass criteria:** Every in-scope finding traces to one or more specific review records and a documented inclusion rule.  
**Fail criteria:** Orphan finding, missing source review, missing criterion, or criticism not preserved.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Governance Traceability

**Governing artifacts:** Governance Decisions, AWS, RLS

### Checks

- [ ] Governance Decision ID recorded.
- [ ] Decision Owner recorded.
- [ ] Decision Date recorded.
- [ ] Evidence and metrics considered recorded.
- [ ] Critical Findings and dissent considered recorded.
- [ ] Decision rationale recorded.
- [ ] Disposition recorded.
- [ ] Decision tied to exact scope ID/version and relevant records.
- [ ] Decision owner has authority for the declared scope; no authority is inferred from another scope.

**Pass criteria:** Decision path, responsible authority, rationale, evidence, and disposition are completely documented.  
**Fail criteria:** Decision lacks an owner, rationale, evidence chain, exact scope link, or authorized decision-maker.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Revision Traceability

**Governing artifacts:** Plate, Mapping, RLS, AWS

### Checks

- [ ] Previous Version recorded where applicable.
- [ ] Previous Artifact ID recorded where applicable.
- [ ] Supersession links recorded where applicable.
- [ ] Historical Reviews preserved and accessible.
- [ ] Historical Decisions preserved and accessible.
- [ ] Version lineage documented.
- [ ] Cross-version metrics and conclusions are not silently mixed.

**Pass criteria:** Version history is navigable and prior audit records remain accessible.  
**Fail criteria:** Broken lineage, overwritten history, inaccessible prior records, or cross-version contamination.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Authority Separation Verification

**Governing artifacts:** Authority Separation Doctrine, M-SPEC, CVA, AWS

### Checks

- [ ] Eligibility is not treated as support.
- [ ] Schema validity is not treated as evidence.
- [ ] CI success is not treated as certification or support.
- [ ] Metrics are not treated as governance decisions.
- [ ] Authority remains local to each layer and scope.
- [ ] No artifact, metric, workflow, schema, or automation step is used as a substitute for evidence or governance judgment.

**Pass criteria:** All governance boundaries are preserved in records and reporting.  
**Fail criteria:** Any layer claims or is relied upon to exercise authority it does not possess.

**Result:** PASS / FAIL  
**Evidence / notes:**

---

## Sample Audit Evidence — Illustrative Only

The following identifiers and values demonstrate a traceability path only. They are not claims that these records exist or that the example has passed an actual audit. Record PASS only after independently verifying each link against real, versioned artifacts.

**Decision:**

- `GDN-2026-0012`

**Scope / Mapping:**

- `MAP-M-001` v`1.1`

**Reviews:**

- `REV-2026-0004`
- `REV-2026-0005`
- `REV-2026-0006`

**Review Log entries:**

- Corresponding `RLE-2026-0044`
- Corresponding `RLE-2026-0045`
- Corresponding `RLE-2026-0046`

**Critical Finding:**

- `CFD-0003`

**Source Plate:**

- `PLT-O-01`

**Illustrative outcome:** An auditor can traverse:

```text
GDN-2026-0012
  → MAP-M-001 v1.1
  → REV-2026-0004 / RLE-2026-0044
  → PLT-O-01
  → Versioned evidence source
```

**Traceability Status:** PASS only if an independent auditor verifies every link. A traceability PASS does not mean support, certification, validity, or truth.

---

## Final Audit Question

Can an independent reviewer trace:

```text
Decision
  → Metrics
  → Reviews and Review Log entries
  → Mapping + Version
  → Plate
  → Evidence
```

using only documented, version-linked records within the declared scope?

- [ ] YES
- [ ] NO

## Final Determination

**Traceability Checklist Status:** PASS / FAIL

**Auditor Signature:** ____________________________  
**Auditor ID:** ____________________________  
**Date:** ____________________________

Any missing, inaccessible, ambiguous, or unverified in-scope link results in FAIL. A PASS reports traceability only; it does not determine support, certification, validity, or truth.

---

## Compact README Version

```markdown
## Traceability

Every claim, review, metric, finding, and decision must be traceable.

Required path:

Plate → Mapping → Review → Review Log → Metrics → Governance Decision

Each artifact must have a stable ID, version, source reference, and audit trail.
The default TCL scope is one Mapping ID + Version; broader Plate Release,
Release / Wheel, and Governance Stack audits must declare coverage and exclusions.
Traceability demonstrates provenance, not support, certification, validity, or truth.

See [TCL v1.0](docs/apex/traceability-checklist-v1.0.md).
```

## Version History

| Version | Status | Change |
|---|---|---|
| TCL-1.0 | Initial | Defines stable IDs, default and broader scope modes, scope inheritance, explicit pass/fail criteria, authority separation, and illustrative audit evidence. |

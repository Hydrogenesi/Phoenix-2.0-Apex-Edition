# 🔥 Phoenix 2.0 Apex Edition Codex

[![Phoenix Repository Audit CI](https://github.com/Hydrogenesi/Phoenix-2.0-Apex-Edition/actions/workflows/phoenix-audit-tests.yml/badge.svg)](https://github.com/Hydrogenesi/Phoenix-2.0-Apex-Edition/actions/workflows/phoenix-audit-tests.yml)

## 📖 Overview

**Phoenix 2.0 Apex Edition** is a comprehensive framework for understanding and implementing recursive harmonic operators, universal laws, and ceremonial mechanics. This codex serves as the definitive reference for the Phoenix 2.0 system, providing structured documentation for developers, researchers, and practitioners.

## Welcome, contributors

New to the repository? Start with the **Phoenix Repository Audit** below. It checks local Git repositories for documentation, operator traceability, tests, and audit evidence, then produces reports you can review before proposing changes.

**What it does not do:** The audit is read-only. A generated report is not proof that a repository satisfies the Phoenix Ruleset, that all tests passed, or that GitHub branch protections are enabled.

## Phoenix Repository Audit: quick start

### 1. Check the prerequisites

- **Git** and **Python 3.11 or 3.12** (the versions targeted by the proposed CI workflow).
- A local checkout containing `phoenix_repository_audit.py` and `test_phoenix_repository_audit.py` at its root.
- **Matplotlib** for PNG chart generation.

From PowerShell in the audit repository's root directory, create an isolated Python environment and install the chart dependency:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "matplotlib>=3.8,<4"
```

Do not commit `.venv` to Git.

### 2. Run the automated tests

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_phoenix_repository_audit.py
```

Run these before opening a pull request that changes the audit script or its reports. The suite includes XML parsing, filtered findings, missing values, escaping, and SHA-256 inventory checks.

### 3. Audit your local repositories

Point `--root` at the directory containing the repositories you want to inspect. Reports are written to `--output-dir`. This example uses a separate report directory:

```powershell
.\.venv\Scripts\python.exe phoenix_repository_audit.py --root "C:\Users\Infin\Documents" --output-dir "C:\Users\Infin\Documents\Phoenix_Audit_Reports"
```

**Tip:** The example paths are specific to one workstation. Replace them with paths that exist on your computer. Only locally discoverable Git repositories are included.

### 4. Review the reports

The audit writes these files to the selected report directory:

- `phoenix_audit_report.html`: browser-friendly summary and charts.
- `phoenix_audit_report.md`: Markdown summary for review.
- `phoenix_audit_report.csv`: spreadsheet-friendly findings.
- `phoenix_audit_report.json`: machine-readable audit results.
- `phoenix_audit_report.xml`: structured XML export of the same filtered audit data.
- PNG and SVG charts: findings by status and gaps by repository.

Treat missing, invalid, and unverified items as **findings to investigate**, not automatic evidence of a governance violation. Verify each item against its source before closing it.

### Example: sample audit report

Sample HTML and XML audit reports are planned, but are not included in this draft. When publishing the README, add `phoenix_sample_audit_report.html` and `phoenix_sample_audit_report.xml` alongside it. Any sample data should be generated from synthetic local Git repositories and clearly identified as illustrative, not evidence about the real Phoenix or Cold Fold repositories.

### XML report format

The generated `phoenix_audit_report.xml` uses a `phoenixAuditReport` root element with a `schema` attribute (currently `phoenix-local-audit-v3`). It represents the same repository selection and severity-filtered findings as the JSON report. The separate sample XML file includes additional `sample`, `origin`, and `notice` markers to identify its synthetic provenance; these are not emitted by the normal audit exporter.

| XML field / path | Meaning |
|---|---|
| `phoenixAuditReport/@schema` | Audit data schema identifier. |
| `generated_utc` | UTC generation timestamp (ISO 8601). |
| `scope` | Local root directory scanned. |
| `repository_count` | Number of repositories selected for the report. |
| `limitations/limitation` | Explicit limits on what the local audit establishes; repeated entry. |
| `filters/filter` | Repository name/path patterns supplied by `--repo`; repeated entry. |
| `severity_filter/severity` | Selected finding severity values supplied by `--severity`; repeated entry. |
| `repositories/repository` | One entry per selected repository. |
| `repository/repository` | Repository's local path. |
| `repository/branch` | Git branch name, if available. |
| `repository/head_commit` | Git HEAD revision, if resolvable. |
| `repository/tracked_file_count` | Count of Git-tracked files, if available. |
| `repository/tracked_sha256/file/@path` | Name of a hashed file; its element text is the SHA-256 digest. |
| `repository/summary/*` | Counts for each audit status (`present`, `missing`, `invalid`, `gap`, `unknown`, `unverified`, `info`). |
| `repository/checks/finding` | A single audit finding; repeated within each repository. |
| `finding/check` | Audit check identifier. |
| `finding/status` | Outcome of the check. |
| `finding/severity` | Audit triage level: `critical`, `high`, `medium`, `review`, or `informational`. |
| `finding/detail` | Human-readable explanation or evidence reference. |

When an optional scalar value is unavailable, the XML element has `nil="true"` instead of text content. Empty collections are represented as empty container elements. XML output is escaped automatically; it is **not** an XML Schema (XSD) certificate or independent validation of the underlying evidence.

## Useful command-line options

Run the audit for particular repositories and severity levels:

```powershell
.\.venv\Scripts\python.exe phoenix_repository_audit.py --root "C:\Users\Infin\Documents" --repo "*Phoenix*" --repo "*cold-fold*" --severity high --severity critical --output-dir "C:\Users\Infin\Documents\Phoenix_Audit_Reports"
```

| Option | What it does |
| --- | --- |
| `--root` | Required local directory to scan for Git repositories. |
| `--output-dir` | Folder for generated reports. |
| `--repo` | Filter by name or relative-path pattern; repeat for multiple patterns. |
| `--severity` | Filter findings by severity; repeat for multiple levels. |
| `--max-depth` | Limit repository-discovery depth. |
| `--strict` | Return a nonzero exit on gaps or when no repositories are selected. |
| `--help` | Display all options and usage examples. |

Severity levels: `critical`, `high`, `medium`, `review`, `informational`. They are **proposed audit triage categories**, not approved Phoenix governance policy.

```powershell
.\.venv\Scripts\python.exe phoenix_repository_audit.py --help
```

## Contributing changes

1. Create a branch for your change and keep it focused on one issue or improvement.
2. Update the audit implementation and its regression tests together when behavior changes.
3. Run the tests above and, when report output changes, generate a fresh local report to inspect each format.
4. Follow the repository [contributing guidance](README.md#contributing), including which tests you actually ran and what remains unverified. Do not report planned checks as completed.
5. Request review before merging. Repository rules and required checks determine whether a merge may proceed. The checklist is a review aid, not proof of approval or enforcement.

### GitHub Actions and the CI badge

The proposed workflow expects these files:

- `phoenix_repository_audit.py`
- `test_phoenix_repository_audit.py`
- `.github/workflows/phoenix-audit-tests.yml`

Before submitting changes, follow the repository [contributing guidance](README.md#contributing). For failing runs or missing artifacts, use the [CI troubleshooting guide](CI_TROUBLESHOOTING.md).

Place the first two files at the repository root and the workflow at the path shown above. Commit them to enable GitHub Actions to recognize the workflow. The proposed CI configuration tests Python 3.11 and 3.12, executes regression tests, performs an audit smoke test (including XML parsing and JSON/XML inventory consistency), and uploads generated reports as artifacts.

The badge at the top is configured to link to the proposed workflow's status. **A passing badge means the configured CI workflow passed; it does not certify every repository or enforce the Phoenix Ruleset across the repository ecosystem.** The workflow and badge status must be verified after the files have been integrated and run on GitHub.

---

**Draft scope:** This file contains the repository introduction and contributor-facing audit documentation. It is not a full replacement for the existing Phoenix repository README. Merge these sections into the canonical README without deleting unrelated project documentation.

# Merge gate (governance phases 1–3)

The merge gate decides **APPROVED** or **BLOCKED** for one CI run. Every threshold
comes from [`governance_policy.json`](governance_policy.json); the evaluator has none
of its own. Anything it cannot validate blocks the merge.

## Files

| Path | What it is |
|---|---|
| `governance/governance_policy.json` | The policy: thresholds, required checks, required artifacts, signing rules |
| `schemas/*.schema.json` | Contracts (JSON Schema 2020-12, closed objects): `governance_policy`, `provenance_status`, `validation_summary`, `status_checks`, `merge_gate_result`, `manifest` |
| `scripts/evaluator.py` | The evaluator library (`evaluate()`, strict format checks, path checks) |
| `scripts/evaluate_merge_gate.py` | CLI: evaluates one run directory, writes `merge_gate_result.json` |
| `scripts/validate_summary_counts.py` | Cross-field count checks (`passed + failed = total_tests`, P0 bounds) |
| `tests/test_governance_schemas.py` | Schema compile, valid/invalid fixtures, timestamp/version/path/required-field tests |
| `tests/test_merge_gate_evaluator.py` | Evaluator matrix EV-001 … EV-030 plus robustness tests |

## Run it

```bash
python scripts/evaluate_merge_gate.py --run-dir reports/runs/<run-id>
# exit 0 = APPROVED, 1 = BLOCKED, 2 = usage error
```

A run directory is `reports/runs/<GITHUB_RUN_ID>-<GITHUB_RUN_ATTEMPT>/` and holds
`provenance_status.json`, `validation_summary.json`, `status_checks.json`,
`manifest.json` (SHA-256 of every other file), the Sigstore bundle that signs the
manifest, and the environment archive. Files not in the manifest block the merge;
the only exceptions are the manifest, its bundle and `merge_gate_result.json`.

## Contracts

- **governance_version:** `1.0.0` is the only accepted value, on every document.
- **run_id:** `<GITHUB_RUN_ID>-<GITHUB_RUN_ATTEMPT>`, e.g. `12345678901-1`. The run directory must be named after it, and every input must carry the same run ID and commit SHA.
- **Timestamps:** RFC 3339 UTC only (`2026-12-12T08:30:00Z`, up to 6 fractional digits). Impossible dates such as 30 February are rejected; jsonschema skips `date-time` by default, so the evaluator enforces it itself.
- **commit_sha:** 40 lowercase hex characters.
- **workflow_url:** an `https://github.com/<owner>/<repo>/actions/runs/<id>` URL.
- **Artifact paths:** relative to the run directory; no leading `/`, drive letter, backslash or `..`; symlinks that resolve outside the run directory are rejected.

## Policy as committed

- **Signing:** Sigstore keyless, required. The certificate identity must be a workflow in this repository and the issuer `https://token.actions.githubusercontent.com`.
- **Thresholds:** minimum coverage 90 %, warning budget 0. Zero failed tests and all P0 tests passing are required.
  The 90 % floor was set from `tau_runtime`, which measured 95 % in CI on 16cb8cb; `coverage_percent` in
  `validation_summary.json` is the `tau_runtime` figure until the root and `cold-fold-engine` suites have a
  measured baseline of their own (they report coverage without a floor for now). The setuptools license
  deprecation lines printed while packages install are not counted as warnings.
- **Required checks:** `tests`, `tau`, `cold-fold-engine`, `cold-fold-release`, `dragon`, `atum`, `cold-fold-framework`.

## Not yet in place

Phases 4–6 are still to come: generating run directories and manifests, signing with
cosign in CI, writing `status_checks.json` from job results, and dashboards. Until the
signing step exists, every real run is BLOCKED on `provenance.signature_present`, and
the gate blocks nothing on GitHub until a ruleset marks it as a required status check.

The `merge-gate` workflow (`.github/workflows/merge-gate.yml`) runs the seven required suites on every pull
request and ends in one job named `merge-gate`, which passes only if all seven passed. That job is the one
status check to mark as required. It does not run the evaluator yet, because every real run is BLOCKED until
signing exists; the evaluator step is added to that job in phases 4–5.

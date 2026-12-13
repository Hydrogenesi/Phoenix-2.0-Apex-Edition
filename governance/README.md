# Governance merge-gate contract (proposal)

This is a repository-local proposal derived from the integration checklist. It
is not an existing approved organizational policy. Changes to required checks,
the artifact set, or retention should be reviewed as governance-policy changes.

## Canonical files

`policy.json` is validated by `policy.schema.json`. The four run artifacts and
their schemas are:

1. `run_manifest.json`: workflow run ID, attempt, source commit, and canonical
   artifact directory.
2. `status_checks.json`: required workflow job names and their actual GitHub
   Actions conclusions.
3. `validation_report.json`: pass/fail verdict and explicit findings.
4. `attestation.json`: allow/deny decision, policy digest, and SHA-256 digests
   for the three evidence files.

Run IDs are the GitHub `run_id` and `run_attempt` pair. Artifacts are stored
under `.governance-artifacts/<run_id>-<run_attempt>/`; path components are
validated and symlinks are rejected. The workflow uploads the run directory
for 90 days as specified by policy.

The attestation is machine-readable and integrity-bound, but not
cryptographically signed. It is not a substitute for GitHub's authenticated
workflow provenance or an externally verifiable signature.

## Enforcement and recovery

The `Governance Merge Gate / governance-gate` workflow job is the required
check candidate. A repository administrator must configure that exact check as
required in branch protection or a ruleset. Workflow files cannot enable
branch protection themselves. This session could not inspect the current
branch-protection settings, so do not consider enforcement active until an
administrator verifies it in repository settings.

The collector runs even when prerequisite jobs fail or are canceled, records
their actual conclusions, and uploads evidence on failed runs. Missing,
skipped, canceled, unknown, inconsistent, malformed, or tampered evidence
blocks the gate. If collection itself is canceled before it starts, GitHub's
required-check behavior should keep the pull request blocked; the administrator
must verify this with a canceled-run test.

For recovery, inspect the failed job and downloaded run artifacts, correct the
source or policy issue, and rerun the workflow. Do not edit evidence from a
completed run; a rerun has a new attempt number and creates a new evidence
directory.

## Checklist

`checklist.md` is generated from `policy.json` with:

```bash
python scripts/governance.py checklist
```

Validate the policy, schemas, and artifacts with:

```bash
python scripts/governance.py validate-policy
python scripts/governance.py validate-run --artifact-dir .governance-artifacts/<run_id>-<run_attempt>
```

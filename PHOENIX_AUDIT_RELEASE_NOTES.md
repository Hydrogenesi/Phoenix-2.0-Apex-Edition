# Phoenix Repository Audit: Proposed Release Notes

**Release status:** Draft for review; no release tag, merge, or GitHub Actions run is verified here.

## Highlights

- Added read-only local Git repository reporting in JSON, CSV, Markdown, HTML, XML, SVG, and PNG.
- Added repository selection, severity filtering, and configurable report directories.
- Added CI coverage for Python 3.11 and 3.12, report-generation regression tests, an audit smoke test, and artifact uploads.
- Added XML/JSON consistency checks, escaped XML value tests, missing-value support, and SHA-256 inventory checks.
- Expanded contributor documentation with example synthetic reports, XML field descriptions, a pull request checklist, and CI troubleshooting guidance.

## Validation and limitations

- **Locally verified:** Nine automated regression tests passed at the time of this draft. A local XML smoke test was previously executed successfully against a temporary Git fixture.
- **Not verified:** GitHub-hosted CI execution, repository integration, remote branch protection, merge approvals, and compliance of real repositories.
- **Governance:** Severity levels and audit manifests are proposed review aids, not evidence that the universal Phoenix Ruleset is enforced.

## Contributor action

Consult [README_draft.md](README_draft.md), follow the repository [contributing guidance](README.md#contributing), and review [CI_TROUBLESHOOTING.md](CI_TROUBLESHOOTING.md) when a run fails.

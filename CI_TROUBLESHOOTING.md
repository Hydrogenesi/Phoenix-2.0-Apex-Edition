# Phoenix Repository Audit: CI Troubleshooting

**Scope:** Proposed GitHub Actions workflow `.github/workflows/phoenix-audit-tests.yml`, with `phoenix_repository_audit.py` and `test_phoenix_repository_audit.py` at repository root. Troubleshooting instructions are proposals grounded in this workflow; GitHub-hosted runs have not been verified for this project.

## First response to a failed or missing run

1. Open the repository's **Actions** tab, select **Phoenix Audit Tests**, open the relevant run and failed job, and inspect the **first failing step** and its log.
2. Record the workflow run link, commit SHA, branch, Python matrix version, failing step, and exact error. Do not mark a check passed based only on an unrelated local test.
3. Compare the committed `.github/workflows/phoenix-audit-tests.yml` with the version tested locally. Check the workflow is enabled.
4. If appropriate, rerun a job after diagnosing the cause; retain the original failed log and subsequent run as separate evidence.

## Failure guide

| Symptom | Check and next action |
|---|---|
| Workflow does not appear/run | Verify the YAML is committed under `.github/workflows/`, the workflow is enabled, and the change matches the `push`/`pull_request` path filters. The workflow also declares `workflow_dispatch` for manual runs. |
| Syntax/configuration failure | Check YAML indentation and job/step keys. Do not treat generic YAML parsing as full GitHub Actions validation. |
| Expected-file or compile step fails | Confirm the two Python files are at the repository root under their exact names; run `python -m py_compile phoenix_repository_audit.py test_phoenix_repository_audit.py`. |
| Matplotlib installation or PNG generation fails | Inspect the dependency-install step and Python version. Verify `matplotlib>=3.8,<4` installs, then rerun tests. |
| Regression test fails | Run `python -m unittest -v test_phoenix_repository_audit.py` in the checked-out source and compare the failing assertion with the generated reports. |
| Audit discovers zero repositories | Confirm checkout succeeded and that the audit's `--root .` points to a Git working tree. Inspect whether `.git` exists in the runner checkout. |
| XML file missing or malformed | Confirm `phoenix_audit_report.xml` exists in `phoenix-audit-ci-reports/`; parse it with `xml.etree.ElementTree` and inspect the report-generation logs. |
| XML/JSON smoke assertion fails | Compare schema identifier, `repository_count`, repository paths, and finding count against `phoenix_audit_report.json`. Compare the same run's outputs, not samples from different runs. |
| HTML or chart assertion fails | Confirm HTML and PNG outputs exist in the configured report directory. Inspect Matplotlib errors before assuming the report is corrupt. |
| Artifact missing | Check report-directory path, successful smoke-test completion, upload step outcome, and `if-no-files-found: error`. This workflow's upload step runs only on success, so a failed job may have no uploaded report artifact. |
| Badge looks wrong or stale | Verify the workflow file, repository URL, and latest run; badge appearance is not sufficient evidence of branch protection or compliance. |

## Local reproduction

Use Python 3.11 or 3.12 and install the chart dependency. From the repository root:

```bash
python -m pip install 'matplotlib>=3.8,<4'
python -m py_compile phoenix_repository_audit.py test_phoenix_repository_audit.py
python -m unittest -v test_phoenix_repository_audit.py
python phoenix_repository_audit.py --root . --output-dir phoenix-audit-ci-reports
python -c "import json,pathlib,xml.etree.ElementTree as ET; p=pathlib.Path('phoenix-audit-ci-reports'); j=json.loads((p/'phoenix_audit_report.json').read_text()); x=ET.parse(p/'phoenix_audit_report.xml').getroot(); assert x.tag == 'phoenixAuditReport'; assert int(x.findtext('repository_count')) == j['repository_count']; assert len(x.findall('repositories/repository')) == j['repository_count']"
```

Review emitted files under `phoenix-audit-ci-reports/`. Running locally does not verify the GitHub Actions runner or remote merge protection.

## Evidence to attach to a pull request

- Commit SHA and affected workflow/job name; test matrix version.
- Link to actual run and relevant error logs, if a run exists.
- Local command/test results with environment details and known limitations.
- Report/artifact location, or a clear statement that no artifact exists.
- Fix applied, retest outcome, unresolved exceptions, and responsible reviewer decision.

Follow the repository [contributing guidance](README.md#contributing). A report is local inspection evidence, **not** independent Phoenix Ruleset approval.

## Official GitHub references

- [Troubleshooting workflows](https://docs.github.com/actions/how-tos/troubleshoot-workflows)
- [Using workflow run logs](https://docs.github.com/actions/how-tos/monitor-workflows/use-workflow-run-logs)
- [Viewing workflow run history](https://docs.github.com/actions/monitoring-and-troubleshooting-workflows/monitoring-workflows/viewing-workflow-run-history)

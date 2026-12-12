"""Phase 3: the merge-gate evaluator test matrix (EV-001 … EV-030).

Each test builds a real run directory under tmp_path/reports/runs/<run-id>, with a
manifest whose hashes match the files on disk, then breaks exactly one thing.
"""
import copy
import hashlib
import json
import os
from pathlib import Path

import pytest

from schema_helper import load_fixture, schema_errors

import evaluate_merge_gate
from evaluator import evaluate, finalize
from validate_summary_counts import check_counts, main as counts_main

POLICY = load_fixture("valid", "governance_policy_valid.json")
PROV = load_fixture("valid", "provenance_v1_0_valid.json")
SUMM = load_fixture("valid", "validation_summary_valid.json")
STAT = load_fixture("valid", "status_checks_valid.json")
RUN = PROV["run_id"]


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, (bytes, bytearray)):
        path.write_bytes(data)
    else:
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")


class Run:
    """A run directory plus the inputs the evaluator reads."""

    def __init__(self, tmp_path: Path):
        self.root = tmp_path / "reports" / "runs"
        self.dir = self.root / RUN
        self.policy = copy.deepcopy(POLICY)
        self.prov = copy.deepcopy(PROV)
        self.summ = copy.deepcopy(SUMM)
        self.stat = copy.deepcopy(STAT)
        self.extra_files = {"logs/pytest.txt": b"120 passed\n"}

    def build(self, manifest_edit=None, write_manifest=True):
        _write(self.dir / "provenance_status.json", self.prov)
        _write(self.dir / "validation_summary.json", self.summ)
        _write(self.dir / "status_checks.json", self.stat)
        _write(self.dir / "environment.tar.gz", b"\x1f\x8b fake archive")
        if self.prov.get("signature", {}).get("bundle_path"):
            _write(self.dir / self.prov["signature"]["bundle_path"],
                   {"mediaType": "application/vnd.dev.sigstore.bundle+json"})
        for rel, data in self.extra_files.items():
            _write(self.dir / rel, data)
        files = []
        for p in sorted(self.dir.rglob("*")):
            rel = p.relative_to(self.dir).as_posix()
            if p.is_file() and rel not in ("manifest.json", "manifest.json.sigstore.json"):
                files.append({"path": rel, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                              "bytes": p.stat().st_size})
        self.manifest = {"governance_version": "1.0.0", "run_id": self.prov.get("run_id", RUN),
                         "commit_sha": self.prov.get("commit_sha"), "generated_at": "2026-12-12T08:30:00Z",
                         "files": files}
        if manifest_edit:
            manifest_edit(self.manifest)
        if write_manifest:
            _write(self.dir / "manifest.json", self.manifest)
        return self

    def evaluate(self):
        return evaluate(self.policy, self.prov, self.summ, self.stat,
                        run_dir=self.dir, run_root=self.root, policy_sha256="d" * 64,
                        evaluated_at="2026-12-12T08:31:00Z")


@pytest.fixture
def run(tmp_path):
    return Run(tmp_path)


def failed(result):
    return {c["id"] for c in result["controls"] if c["status"] == "FAIL"}


def blocked_by(result, *control_prefixes):
    assert result["decision"] == "BLOCKED", "expected BLOCKED"
    f = failed(result)
    for pre in control_prefixes:
        assert any(x.startswith(pre) for x in f), f"no failed control starting {pre!r}; failed: {sorted(f)}"
    assert schema_errors(result, "merge_gate_result") == []


# ------------------------------------------------------------------ happy path
def test_EV001_all_controls_pass(run):
    r = run.build().evaluate()
    assert r["decision"] == "APPROVED", r["reasons"]
    assert r["reasons"] == [] and failed(r) == set()
    assert schema_errors(r, "merge_gate_result") == []


# ------------------------------------------------------------------ validation
def test_EV002_failed_tests(run):
    run.summ.update(passed=119, failed=1)
    blocked_by(run.build().evaluate(), "validation.failures")


def test_EV003_coverage_below_threshold(run):
    run.policy["validation"]["min_coverage_percent"] = 80
    blocked_by(run.build().evaluate(), "validation.coverage")


def test_EV004_p0_not_all_passed(run):
    run.summ["p0_passed"] = 19
    blocked_by(run.build().evaluate(), "validation.p0")


def test_EV005_warning_budget_exceeded(run):
    run.policy["validation"]["max_warnings"] = 1
    blocked_by(run.build().evaluate(), "validation.warnings")


# ------------------------------------------------------------------ artifacts
def test_EV006_manifest_missing(run):
    blocked_by(run.build(write_manifest=False).evaluate(), "artifact.manifest_present")


def test_EV007_manifest_verification_fails(run):
    run.build()
    (run.dir / "logs" / "unlisted.txt").write_text("sneaked in", encoding="utf-8")
    blocked_by(run.evaluate(), "artifact.manifest_verified")


def test_EV007b_manifest_for_another_run(run):
    blocked_by(run.build(manifest_edit=lambda m: m.update(run_id="99999999999-1")).evaluate(),
               "artifact.manifest_verified")


def test_EV008_sha_verification_fails(run):
    run.build()
    (run.dir / "logs" / "pytest.txt").write_bytes(b"121 passed\n")  # same size, new content
    blocked_by(run.evaluate(), "artifact.sha256")


# ------------------------------------------------------------------ provenance
def test_EV009_signature_missing(run):
    run.prov["signature"].update(present=False, verified=False, bundle_path=None,
                                 certificate_identity=None, certificate_oidc_issuer=None)
    blocked_by(run.build().evaluate(), "provenance.signature_present")


def test_EV010_signature_invalid(run):
    run.prov["signature"]["verified"] = False
    blocked_by(run.build().evaluate(), "provenance.signature_valid")


def test_EV010b_signature_from_wrong_identity(run):
    run.prov["signature"]["certificate_identity"] = \
        "https://github.com/someone-else/fork/.github/workflows/x.yml@refs/heads/main"
    blocked_by(run.build().evaluate(), "provenance.signature_valid")


def test_EV010c_signature_from_wrong_issuer(run):
    run.prov["signature"]["certificate_oidc_issuer"] = "https://accounts.example.com"
    blocked_by(run.build().evaluate(), "provenance.signature_valid")


def test_EV011_history_validation_fails(run):
    run.prov["history_validated"] = False
    blocked_by(run.build().evaluate(), "provenance.history")


def test_EV012_environment_archive_missing(run):
    run.build()
    (run.dir / "environment.tar.gz").unlink()
    blocked_by(run.evaluate(), "provenance.environment_archive", "artifact.required_set")


# ------------------------------------------------------------------ status checks
def test_EV013_required_check_missing(run):
    run.stat["checks"] = [c for c in run.stat["checks"] if c["name"] != "tau"]
    blocked_by(run.build().evaluate(), "status_checks.tau")


def test_EV014_required_check_fails(run):
    run.stat["checks"][2]["conclusion"] = "FAIL"
    blocked_by(run.build().evaluate(), "status_checks.cold_fold_engine")


def test_EV015_matrix_aggregate_fails(run):
    run.stat["checks"][0]["matrix"][1]["conclusion"] = "FAIL"  # job says PASS, a cell failed
    assert run.stat["checks"][0]["conclusion"] == "PASS"
    blocked_by(run.build().evaluate(), "status_checks.tests")


# ------------------------------------------------------------------ schema
def test_EV016_provenance_schema_invalid(run):
    del run.prov["history_validated"]
    blocked_by(run.build().evaluate(), "schema.provenance_status")


def test_EV017_validation_summary_invalid(run):
    run.summ["coverage_percent"] = "high"
    blocked_by(run.build().evaluate(), "schema.validation_summary")


def test_EV018_status_checks_invalid(run):
    run.stat["checks"][0]["conclusion"] = "green"
    blocked_by(run.build().evaluate(), "schema.status_checks")


def test_EV019_merge_gate_result_invalid():
    bad = {"decision": "APPROVED", "controls": [], "reasons": []}  # an evaluator bug
    r = finalize(bad)
    assert r["decision"] == "BLOCKED"
    assert failed(r) == {"schema.merge_gate_result"}
    assert schema_errors(r, "merge_gate_result") == []


# ------------------------------------------------------------------ paths
def test_EV020_artifact_outside_run_directory(run, tmp_path):
    outside = tmp_path / "elsewhere.txt"
    outside.write_text("not in this run", encoding="utf-8")
    run.build()
    link = run.dir / "logs" / "escape.txt"
    try:
        os.symlink(outside, link)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not permitted on this platform")
    run.manifest["files"].append({"path": "logs/escape.txt", "sha256": "0" * 64, "bytes": 0})
    _write(run.dir / "manifest.json", run.manifest)
    blocked_by(run.evaluate(), "paths.artifacts")


def test_EV021_path_traversal(run):
    blocked_by(run.build(manifest_edit=lambda m: m["files"].append(
        {"path": "../other-run/secret.json", "sha256": "0" * 64, "bytes": 1})).evaluate(),
        "paths.artifacts")


def test_EV021b_traversal_in_manifest_path(run):
    run.prov["manifest_path"] = "../manifest.json"
    blocked_by(run.build().evaluate(), "schema.provenance_status", "paths.manifest")


def test_EV022_absolute_artifact_path(run):
    blocked_by(run.build(manifest_edit=lambda m: m["files"].append(
        {"path": "/etc/passwd", "sha256": "0" * 64, "bytes": 1})).evaluate(), "paths.artifacts")


def test_EV022b_windows_drive_path(run):
    blocked_by(run.build(manifest_edit=lambda m: m["files"].append(
        {"path": "C:/Windows/win.ini", "sha256": "0" * 64, "bytes": 1})).evaluate(), "paths.artifacts")


def test_run_dir_not_named_after_run_id(run, tmp_path):
    run.build()
    other = run.root / "11111111111-1"
    run.dir.rename(other)
    run.dir = other
    blocked_by(run.evaluate(), "paths.run_dir")


# ------------------------------------------------------------------ contract
def test_EV023_governance_version_invalid(run):
    run.summ["governance_version"] = "2.0.0"
    blocked_by(run.build().evaluate(), "contract.validation_summary.governance_version",
               "schema.validation_summary")


def test_EV024_governance_version_missing(run):
    del run.stat["governance_version"]
    blocked_by(run.build().evaluate(), "contract.status_checks.governance_version",
               "schema.status_checks")


def test_EV024b_policy_governance_version_missing(run):
    del run.policy["governance_version"]
    blocked_by(run.build().evaluate(), "contract.governance_policy.governance_version",
               "schema.governance_policy")


# ------------------------------------------------------------------ metadata
def test_EV025_run_id_missing(run):
    del run.prov["run_id"]
    r = run.build().evaluate()
    blocked_by(r, "metadata.run_id")
    assert r["run_id"] is None


def test_EV026_commit_sha_invalid(run):
    run.summ["commit_sha"] = "3103afb"
    blocked_by(run.build().evaluate(), "metadata.commit_sha")


def test_EV027_workflow_url_invalid(run):
    run.prov["workflow_url"] = "https://github.com/Hydrogenesi/Phoenix-2.0-Apex-Edition/pull/146"
    r = run.build().evaluate()
    blocked_by(r, "metadata.workflow_url")
    assert r["workflow_url"] is None


def test_inputs_from_different_runs(run):
    run.stat["run_id"] = "22222222222-1"
    blocked_by(run.build().evaluate(), "metadata.consistency")


# ------------------------------------------------------------------ aggregation
def test_EV028_all_checks_pass(run):
    r = run.build().evaluate()
    status = [c for c in r["controls"] if c["category"] == "status_checks"]
    assert len(status) == len(POLICY["required_checks"])
    assert all(c["status"] == "PASS" for c in status)
    assert r["decision"] == "APPROVED"


def test_EV029_one_check_fails(run):
    run.stat["checks"][1]["conclusion"] = "FAIL"
    r = run.build().evaluate()
    blocked_by(r, "status_checks.tau")
    assert [c["id"] for c in r["controls"] if c["status"] == "FAIL"] == ["status_checks.tau"]


def test_EV030_one_check_skipped(run):
    run.stat["checks"][3]["conclusion"] = "SKIPPED"
    blocked_by(run.build().evaluate(), "status_checks.cold_fold_release")


# ------------------------------------------------------------------ policy-driven and robustness
def test_measure_first_policy_ignores_low_coverage_and_many_warnings(run):
    run.summ.update(coverage_percent=0.0, warnings=500)
    assert run.policy["validation"]["min_coverage_percent"] == 0
    assert run.policy["validation"]["max_warnings"] is None
    assert run.build().evaluate()["decision"] == "APPROVED"


def test_signature_not_required_when_policy_says_so(run):
    run.policy["provenance"]["require_signature"] = False
    run.prov["signature"].update(present=False, verified=False, bundle_path=None,
                                 certificate_identity=None, certificate_oidc_issuer=None)
    assert run.build().evaluate()["decision"] == "APPROVED"


@pytest.mark.parametrize("missing", ["policy", "prov", "summ", "stat"])
def test_missing_input_blocks_without_crashing(run, missing):
    run.build()
    setattr(run, missing, None)
    r = run.evaluate()
    assert r["decision"] == "BLOCKED"
    assert schema_errors(r, "merge_gate_result") == []


def test_garbage_inputs_block_without_crashing(run):
    run.build()
    run.prov, run.summ, run.stat = [], "x", 42
    r = run.evaluate()
    assert r["decision"] == "BLOCKED" and schema_errors(r, "merge_gate_result") == []


# ------------------------------------------------------------------ cross-field counts
@pytest.mark.parametrize("change,expect", [
    ({}, []),
    ({"passed": 119}, ["passed (119) + failed (0) != total_tests (120)"]),
    ({"p0_passed": 21}, ["p0_passed (21) > p0_total (20)"]),
    ({"p0_total": 121, "p0_passed": 121}, ["p0_total (121) > total_tests (120)"]),
])
def test_check_counts(change, expect):
    assert check_counts({**SUMM, **change}) == expect


def test_counts_cli(tmp_path):
    good, bad = tmp_path / "good.json", tmp_path / "bad.json"
    _write(good, SUMM)
    _write(bad, {**SUMM, "passed": 1})
    assert counts_main(["x", str(good)]) == 0
    assert counts_main(["x", str(bad)]) == 1


# ------------------------------------------------------------------ CLI end to end
def test_cli_approves_and_writes_result(run, tmp_path):
    run.build()
    policy_file = tmp_path / "policy.json"
    _write(policy_file, run.policy)
    code = evaluate_merge_gate.main(["--run-dir", str(run.dir), "--run-root", str(run.root),
                                     "--policy", str(policy_file)])
    out = json.loads((run.dir / "merge_gate_result.json").read_text(encoding="utf-8"))
    assert code == 0 and out["decision"] == "APPROVED"
    assert out["policy_sha256"] == hashlib.sha256(policy_file.read_bytes()).hexdigest()
    # the result file itself must not break a re-evaluation of the same directory
    assert evaluate_merge_gate.main(["--run-dir", str(run.dir), "--run-root", str(run.root),
                                     "--policy", str(policy_file)]) == 0


def test_cli_blocks_with_exit_1(run, tmp_path):
    run.summ.update(passed=119, failed=1)
    run.build()
    policy_file = tmp_path / "policy.json"
    _write(policy_file, run.policy)
    assert evaluate_merge_gate.main(["--run-dir", str(run.dir), "--run-root", str(run.root),
                                     "--policy", str(policy_file)]) == 1

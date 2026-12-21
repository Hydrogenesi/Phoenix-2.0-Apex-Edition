import json

import pytest

from scripts import governance

COMMIT = "a" * 40


def new_artifact_dir(tmp_path, run_id="12345", attempt="1"):
    return tmp_path / ".governance-artifacts" / f"{run_id}-{attempt}"


def make_evidence(tmp_path, checks=None):
    directory = new_artifact_dir(tmp_path)
    decision = governance.collect_artifacts(
        directory,
        "12345",
        "1",
        COMMIT,
        checks
        if checks is not None
        else {"governance-validation": "success", "signature-tests": "success"},
    )
    return directory, decision


def test_policy_schemas_and_generated_checklist_are_valid():
    policy, validators = governance.load_policy()

    assert policy["required_checks"] == ["governance-validation", "signature-tests"]
    assert set(validators) == set(governance.ARTIFACT_NAMES)
    governance.verify_checklist()


def test_valid_run_creates_four_consistent_artifacts(tmp_path):
    directory, decision = make_evidence(tmp_path)

    assert decision == "allow"
    assert sorted(path.name for path in directory.iterdir()) == sorted(
        governance.ARTIFACT_NAMES
    )
    assert governance.validate_run(directory) == "allow"


@pytest.mark.parametrize(
    "checks",
    [
        {"governance-validation": "success"},
        {"governance-validation": "success", "signature-tests": "cancelled"},
        {"governance-validation": "success", "signature-tests": "skipped"},
        {"governance-validation": "failure", "signature-tests": "success"},
    ],
)
def test_missing_or_unsuccessful_required_jobs_deny_gate(tmp_path, checks):
    directory, decision = make_evidence(tmp_path, checks)

    assert decision == "deny"
    assert governance.validate_run(directory) == "deny"


def test_refuses_status_not_declared_by_policy(tmp_path):
    with pytest.raises(governance.GovernanceError, match="not declared"):
        governance.collect_artifacts(
            new_artifact_dir(tmp_path),
            "12345",
            "1",
            COMMIT,
            {"unexpected-check": "success"},
        )


@pytest.mark.parametrize(
    ("run_id", "attempt", "commit"),
    [("../12345", "1", COMMIT), ("12345", "0", COMMIT), ("12345", "1", "bad")],
)
def test_rejects_invalid_run_identity_and_sha(tmp_path, run_id, attempt, commit):
    with pytest.raises(governance.GovernanceError):
        governance.collect_artifacts(
            new_artifact_dir(tmp_path, run_id, attempt),
            run_id,
            attempt,
            commit,
            {"governance-validation": "success", "signature-tests": "success"},
        )


def test_rejects_directory_name_that_conflicts_with_run_identity(tmp_path):
    with pytest.raises(governance.GovernanceError, match="must be named"):
        governance.collect_artifacts(
            new_artifact_dir(tmp_path, "12345", "2"),
            "12345",
            "1",
            COMMIT,
            {"governance-validation": "success", "signature-tests": "success"},
        )


def test_rejects_symlinked_artifact_root(tmp_path):
    real_root = tmp_path / "real-artifacts"
    real_root.mkdir()
    artifact_root = tmp_path / ".governance-artifacts"
    artifact_root.symlink_to(real_root, target_is_directory=True)

    with pytest.raises(governance.GovernanceError, match="symlinks"):
        governance.collect_artifacts(
            artifact_root / "12345-1",
            "12345",
            "1",
            COMMIT,
            {"governance-validation": "success", "signature-tests": "success"},
        )


def test_rejects_malformed_json(tmp_path):
    directory, _ = make_evidence(tmp_path)
    (directory / "status_checks.json").write_text("{", encoding="utf-8")

    with pytest.raises(governance.GovernanceError, match="valid JSON"):
        governance.validate_run(directory)


def test_rejects_missing_evidence(tmp_path):
    directory, _ = make_evidence(tmp_path)
    (directory / "validation_report.json").unlink()

    with pytest.raises(governance.GovernanceError, match="required evidence is missing"):
        governance.validate_run(directory)


def test_rejects_unregistered_evidence_file(tmp_path):
    directory, _ = make_evidence(tmp_path)
    (directory / "unexpected.json").write_text("{}", encoding="utf-8")

    with pytest.raises(governance.GovernanceError, match="unregistered files"):
        governance.validate_run(directory)


def test_rejects_tampered_evidence_hash(tmp_path):
    directory, _ = make_evidence(tmp_path)
    with (directory / "status_checks.json").open(encoding="utf-8") as source:
        status = json.load(source)
    status["checks"][0]["conclusion"] = "failure"
    (directory / "status_checks.json").write_text(
        json.dumps(status), encoding="utf-8"
    )

    with pytest.raises(governance.GovernanceError, match="integrity check failed"):
        governance.validate_run(directory)


def test_rejects_inconsistent_run_identity(tmp_path):
    directory, _ = make_evidence(tmp_path)
    report_path = directory / "validation_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["run_attempt"] = "2"
    report_path.write_text(json.dumps(report), encoding="utf-8")
    attestation_path = directory / "attestation.json"
    attestation = json.loads(attestation_path.read_text(encoding="utf-8"))
    attestation["evidence"]["validation_report.json"]["sha256"] = (
        governance.sha256_file(report_path)
    )
    attestation_path.write_text(json.dumps(attestation), encoding="utf-8")

    with pytest.raises(governance.GovernanceError, match="does not match"):
        governance.validate_run(directory)


def test_rejects_artifact_that_violates_schema(tmp_path):
    directory, _ = make_evidence(tmp_path)
    manifest_path = directory / "run_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["unregistered_field"] = "not allowed"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(governance.GovernanceError, match="violates its schema"):
        governance.validate_run(directory)


def test_rejects_attestation_that_claims_allow_after_failed_check(tmp_path):
    directory, _ = make_evidence(
        tmp_path, {"governance-validation": "failure", "signature-tests": "success"}
    )
    attestation_path = directory / "attestation.json"
    attestation = json.loads(attestation_path.read_text(encoding="utf-8"))
    attestation["decision"] = "allow"
    attestation_path.write_text(json.dumps(attestation), encoding="utf-8")

    with pytest.raises(governance.GovernanceError, match="decision conflicts"):
        governance.validate_run(directory)


def test_rejects_symlinked_artifact(tmp_path):
    directory, _ = make_evidence(tmp_path)
    original = directory / "status_checks.json"
    target = tmp_path / "outside.json"
    target.write_bytes(original.read_bytes())
    original.unlink()
    original.symlink_to(target)

    with pytest.raises(governance.GovernanceError, match="missing or unsafe"):
        governance.validate_run(directory)


def test_refuses_overwriting_existing_run_evidence(tmp_path):
    directory, _ = make_evidence(tmp_path)

    with pytest.raises(governance.GovernanceError, match="refusing to overwrite"):
        governance.collect_artifacts(
            directory,
            "12345",
            "1",
            COMMIT,
            {"governance-validation": "success", "signature-tests": "success"},
        )


def test_policy_rejects_unexpected_properties(tmp_path, monkeypatch):
    policy_path = tmp_path / "policy.json"
    policy = json.loads(governance.POLICY_PATH.read_text(encoding="utf-8"))
    policy["allow_skipped_required_checks"] = True
    policy_path.write_text(json.dumps(policy), encoding="utf-8")
    monkeypatch.setattr(governance, "POLICY_PATH", policy_path)

    with pytest.raises(governance.GovernanceError, match="invalid governance policy"):
        governance.load_policy()


def test_policy_rejects_malformed_json(tmp_path, monkeypatch):
    policy_path = tmp_path / "policy.json"
    policy_path.write_text("{", encoding="utf-8")
    monkeypatch.setattr(governance, "POLICY_PATH", policy_path)

    with pytest.raises(governance.GovernanceError, match="valid JSON"):
        governance.load_policy()


def test_cli_finalize_and_validate_run_exit_with_gate_decision(tmp_path):
    passing_dir = new_artifact_dir(tmp_path, "200", "1")
    passing_args = [
        "finalize",
        "--run-id",
        "200",
        "--run-attempt",
        "1",
        "--commit-sha",
        COMMIT,
        "--artifact-dir",
        str(passing_dir),
        "--check",
        "governance-validation=success",
        "--check",
        "signature-tests=success",
    ]
    assert governance.main(passing_args) == 0
    assert governance.main(["validate-run", "--artifact-dir", str(passing_dir)]) == 0

    failing_dir = new_artifact_dir(tmp_path, "201", "1")
    failing_args = [
        "finalize",
        "--run-id",
        "201",
        "--run-attempt",
        "1",
        "--commit-sha",
        COMMIT,
        "--artifact-dir",
        str(failing_dir),
        "--check",
        "governance-validation=success",
        "--check",
        "signature-tests=cancelled",
    ]
    assert governance.main(failing_args) == 1
    assert governance.main(["validate-run", "--artifact-dir", str(failing_dir)]) == 1

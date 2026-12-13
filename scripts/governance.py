#!/usr/bin/env python3
"""Validate governance policy and generate integrity-bound run evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, ValidationError

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "governance" / "policy.json"
POLICY_SCHEMA_PATH = ROOT / "governance" / "policy.schema.json"
SCHEMA_DIR = ROOT / "governance" / "schemas"
CHECKLIST_PATH = ROOT / "governance" / "checklist.md"
ARTIFACT_NAMES = (
    "run_manifest.json",
    "status_checks.json",
    "validation_report.json",
    "attestation.json",
)
STATUS_NAMES = ARTIFACT_NAMES[:3]
JOB_CONCLUSIONS = {"success", "failure", "cancelled", "skipped"}


class GovernanceError(Exception):
    """A policy, schema, or evidence contract violation."""


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise GovernanceError(f"cannot read valid JSON from {path}: {error}") from error


def load_policy() -> tuple[dict[str, Any], dict[str, Draft202012Validator]]:
    policy_schema = load_json(POLICY_SCHEMA_PATH)
    try:
        Draft202012Validator.check_schema(policy_schema)
        Draft202012Validator(policy_schema).validate(load_json(POLICY_PATH))
    except (SchemaError, ValidationError) as error:
        raise GovernanceError(f"invalid governance policy: {error.message}") from error

    policy = load_json(POLICY_PATH)
    if set(policy["artifacts"]) != set(ARTIFACT_NAMES):
        raise GovernanceError("policy must list each canonical artifact exactly once")

    validators: dict[str, Draft202012Validator] = {}
    for name in ARTIFACT_NAMES:
        schema_path = SCHEMA_DIR / name.replace(".json", ".schema.json")
        schema = load_json(schema_path)
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as error:
            raise GovernanceError(f"invalid schema {schema_path}: {error.message}") from error
        validators[name] = Draft202012Validator(schema)
    return policy, validators


def validate_instance(
    name: str, instance: Any, validators: dict[str, Draft202012Validator]
) -> None:
    try:
        validators[name].validate(instance)
    except ValidationError as error:
        location = ".".join(str(part) for part in error.absolute_path) or "<root>"
        raise GovernanceError(f"{name} violates its schema at {location}: {error.message}") from error


def render_checklist(policy: dict[str, Any]) -> str:
    lines = [
        "<!-- Generated from governance/policy.json; do not edit by hand. -->",
        "# Governance checklist",
        "",
        "## Required checks",
        "",
    ]
    lines.extend(f"- [ ] `{name}`" for name in policy["required_checks"])
    lines.extend(["", "## Required evidence", ""])
    lines.extend(f"- [ ] `{name}`" for name in policy["artifacts"])
    lines.extend(["", f"Artifact retention: {policy['artifact_retention_days']} days.", ""])
    return "\n".join(lines)


def verify_checklist() -> None:
    policy, _ = load_policy()
    expected = render_checklist(policy)
    if not CHECKLIST_PATH.exists() or CHECKLIST_PATH.read_text(encoding="utf-8") != expected:
        raise GovernanceError("governance/checklist.md is stale; run the checklist command")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def canonical_artifact_directory(
    path: Path, run_id: str, run_attempt: str
) -> Path:
    if not re.fullmatch(r"[0-9]+", run_id):
        raise GovernanceError("run_id must contain only decimal digits")
    if not re.fullmatch(r"[1-9][0-9]*", run_attempt):
        raise GovernanceError("run_attempt must be a positive decimal integer")
    expected_name = f"{run_id}-{run_attempt}"
    if path.name != expected_name:
        raise GovernanceError(f"artifact directory must be named {expected_name}")
    if ".." in path.parts or path.parent.name != ".governance-artifacts":
        raise GovernanceError("artifacts must be stored under .governance-artifacts/<run>-<attempt>")
    if any(parent.is_symlink() for parent in (path, *path.parents)):
        raise GovernanceError("artifact paths must not contain symlinks")
    return path


def collect_artifacts(
    artifact_dir: Path,
    run_id: str,
    run_attempt: str,
    commit_sha: str,
    check_results: dict[str, str],
) -> str:
    policy, validators = load_policy()
    canonical_artifact_directory(artifact_dir, run_id, run_attempt)
    if not re.fullmatch(r"[0-9a-f]{40,64}", commit_sha):
        raise GovernanceError("commit_sha must be a full lowercase Git SHA")
    required_checks = policy["required_checks"]
    if set(check_results) - set(required_checks):
        raise GovernanceError("status inputs contain checks not declared by policy")
    if any(value not in JOB_CONCLUSIONS for value in check_results.values()):
        raise GovernanceError("check conclusions must be GitHub job conclusions")
    if artifact_dir.exists():
        raise GovernanceError(f"refusing to overwrite evidence directory {artifact_dir}")
    artifact_dir.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    artifact_dir.mkdir(parents=True, mode=0o700)

    common = {
        "contract_version": policy["contract_version"],
        "run_id": run_id,
        "run_attempt": run_attempt,
        "commit_sha": commit_sha,
    }
    manifest = {
        **common,
        "artifact_directory": artifact_dir.name,
    }
    checks = [
        {
            "name": name,
            "conclusion": check_results.get(name, "unknown"),
            "required": True,
        }
        for name in required_checks
    ]
    status_checks = {**common, "checks": checks}
    findings = [
        {
            "check": check["name"],
            "message": (
                "required check did not conclude successfully "
                f"(conclusion: {check['conclusion']})"
            ),
        }
        for check in checks
        if check["conclusion"] != "success"
    ]
    report = {
        **common,
        "verdict": "fail" if findings else "pass",
        "findings": findings,
    }

    payloads = {
        "run_manifest.json": manifest,
        "status_checks.json": status_checks,
        "validation_report.json": report,
    }
    for name, payload in payloads.items():
        validate_instance(name, payload, validators)
        write_json(artifact_dir / name, payload)

    attestation = {
        **common,
        "decision": "deny" if findings else "allow",
        "policy_sha256": sha256_file(POLICY_PATH),
        "evidence": {
            name: {"path": name, "sha256": sha256_file(artifact_dir / name)}
            for name in STATUS_NAMES
        },
    }
    validate_instance("attestation.json", attestation, validators)
    write_json(artifact_dir / "attestation.json", attestation)
    validate_run(artifact_dir)
    return attestation["decision"]


def validate_run(artifact_dir: Path) -> str:
    policy, validators = load_policy()
    if (
        ".." in artifact_dir.parts
        or artifact_dir.parent.name != ".governance-artifacts"
        or any(parent.is_symlink() for parent in (artifact_dir, *artifact_dir.parents))
        or not artifact_dir.is_dir()
    ):
        raise GovernanceError("artifact directory is missing or is a symlink")
    actual_names = {entry.name for entry in artifact_dir.iterdir()}
    missing = set(ARTIFACT_NAMES) - actual_names
    unexpected = actual_names - set(ARTIFACT_NAMES)
    if missing:
        raise GovernanceError(f"required evidence is missing: {', '.join(sorted(missing))}")
    if unexpected:
        raise GovernanceError(
            f"artifact directory contains unregistered files: {', '.join(sorted(unexpected))}"
        )

    artifacts: dict[str, dict[str, Any]] = {}
    for name in ARTIFACT_NAMES:
        path = artifact_dir / name
        if path.is_symlink() or not path.is_file():
            raise GovernanceError(f"required evidence file is missing or unsafe: {name}")
        payload = load_json(path)
        validate_instance(name, payload, validators)
        artifacts[name] = payload

    manifest = artifacts["run_manifest.json"]
    status = artifacts["status_checks.json"]
    report = artifacts["validation_report.json"]
    attestation = artifacts["attestation.json"]
    if attestation["policy_sha256"] != sha256_file(POLICY_PATH):
        raise GovernanceError("policy digest does not match the current policy")
    for name in STATUS_NAMES:
        reference = attestation["evidence"][name]
        if reference["path"] != name or reference["sha256"] != sha256_file(artifact_dir / name):
            raise GovernanceError(f"evidence integrity check failed for {name}")

    identity = ("run_id", "run_attempt", "commit_sha")
    expected_directory = f"{manifest['run_id']}-{manifest['run_attempt']}"
    if artifact_dir.name != expected_directory or manifest["artifact_directory"] != expected_directory:
        raise GovernanceError("artifact directory does not match the immutable run identity")
    for name, artifact in (
        ("status_checks.json", status),
        ("validation_report.json", report),
        ("attestation.json", attestation),
    ):
        if any(artifact[key] != manifest[key] for key in identity):
            raise GovernanceError(f"{name} does not match the run manifest")

    checks = status["checks"]
    check_names = [check["name"] for check in checks]
    required = policy["required_checks"]
    if len(check_names) != len(set(check_names)) or set(check_names) != set(required):
        raise GovernanceError("status checks do not match the policy's required checks")
    if any(check["required"] is not True for check in checks):
        raise GovernanceError("all policy checks must be marked required")

    failed_checks = [check for check in checks if check["conclusion"] != "success"]
    expected_verdict = "fail" if failed_checks else "pass"
    expected_decision = "deny" if failed_checks else "allow"
    if report["verdict"] != expected_verdict:
        raise GovernanceError("validation report verdict conflicts with status checks")
    expected_findings = [
        {
            "check": check["name"],
            "message": (
                "required check did not conclude successfully "
                f"(conclusion: {check['conclusion']})"
            ),
        }
        for check in failed_checks
    ]
    if report["findings"] != expected_findings:
        raise GovernanceError("validation report findings conflict with status checks")
    if attestation["decision"] != expected_decision:
        raise GovernanceError("attestation decision conflicts with status checks")
    return expected_decision


def parse_check(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("checks must use NAME=CONCLUSION")
    name, conclusion = value.split("=", 1)
    if not name or not conclusion:
        raise argparse.ArgumentTypeError("checks must use NAME=CONCLUSION")
    return name, conclusion


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate-policy", help="validate policy and artifact schemas")
    checklist = commands.add_parser("checklist", help="generate the policy checklist")
    checklist.add_argument("--check", action="store_true", help="fail if the checked-in checklist is stale")
    finalize = commands.add_parser("finalize", help="write and validate run evidence")
    finalize.add_argument("--run-id", required=True)
    finalize.add_argument("--run-attempt", required=True)
    finalize.add_argument("--commit-sha", required=True)
    finalize.add_argument("--artifact-dir", type=Path, required=True)
    finalize.add_argument("--check", action="append", type=parse_check, default=[])
    validate = commands.add_parser("validate-run", help="validate a completed evidence directory")
    validate.add_argument("--artifact-dir", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate-policy":
            load_policy()
            verify_checklist()
            print("Governance policy, schemas, and generated checklist are valid.")
            return 0
        if args.command == "checklist":
            policy, _ = load_policy()
            content = render_checklist(policy)
            if args.check:
                verify_checklist()
            else:
                CHECKLIST_PATH.write_text(content, encoding="utf-8")
            return 0
        if args.command == "finalize":
            results: dict[str, str] = {}
            for name, conclusion in args.check:
                if name in results:
                    raise GovernanceError(f"duplicate status input for {name}")
                results[name] = conclusion
            decision = collect_artifacts(
                args.artifact_dir,
                args.run_id,
                args.run_attempt,
                args.commit_sha,
                results,
            )
            print(f"Governance decision: {decision}")
            return 0 if decision == "allow" else 1
        decision = validate_run(args.artifact_dir)
        print(f"Governance evidence valid; decision: {decision}")
        return 0 if decision == "allow" else 1
    except GovernanceError as error:
        print(f"governance validation failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

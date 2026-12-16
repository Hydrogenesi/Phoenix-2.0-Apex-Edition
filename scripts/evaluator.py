"""Merge-gate evaluator: decides APPROVED or BLOCKED for one CI run.

Every threshold comes from the governance policy (governance/governance_policy.json).
The evaluator never raises on bad input: anything it cannot validate becomes a FAIL
control, and any FAIL control blocks the merge.

Inputs (all JSON, all validated against schemas/):
  policy              governance_policy.schema.json
  provenance_status   provenance_status.schema.json
  validation_summary  validation_summary.schema.json
  status_checks       status_checks.schema.json
  run_dir/<manifest>  manifest.schema.json  (path named by provenance_status.manifest_path)

Output: a dict valid against merge_gate_result.schema.json.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

from jsonschema import Draft202012Validator, FormatChecker

from validate_summary_counts import check_counts

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas"
SUPPORTED_GOVERNANCE_VERSIONS = ("1.0.0",)
GOVERNANCE_VERSION = SUPPORTED_GOVERNANCE_VERSIONS[-1]

_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z$")
_RUN_ID = re.compile(r"^[1-9]\d*-[1-9]\d*$")
_SHA40 = re.compile(r"^[0-9a-f]{40}$")
_WORKFLOW_URL = re.compile(
    r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/actions/runs/[1-9]\d*(/attempts/[1-9]\d*)?$"
)

# Files in a run directory that the manifest cannot list: the manifest itself, the
# Sigstore bundle that signs it, and the evaluator's own output.
RESULT_NAME = "merge_gate_result.json"


# --------------------------------------------------------------------------- formats
def _strict_datetime(value: object) -> bool:
    if not isinstance(value, str) or not _TIMESTAMP.match(value):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:  # e.g. month 13, Feb 30
        return False
    return True


def _strict_uri(value: object) -> bool:
    if not isinstance(value, str) or any(c.isspace() for c in value):
        return False
    parts = urlparse(value)
    return parts.scheme == "https" and bool(parts.netloc)


def format_checker() -> FormatChecker:
    """FormatChecker whose date-time and uri checks always run.

    jsonschema skips these formats unless optional packages are installed, so a
    malformed timestamp would otherwise pass silently.
    """
    fc = FormatChecker()
    fc.checkers["date-time"] = (_strict_datetime, ())
    fc.checkers["uri"] = (_strict_uri, ())
    return fc


# --------------------------------------------------------------------------- schemas
def load_schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / f"{name}.schema.json").read_text(encoding="utf-8"))


def validator(name: str) -> Draft202012Validator:
    return Draft202012Validator(load_schema(name), format_checker=format_checker())


def schema_errors(doc: object, name: str) -> list[str]:
    """Return readable schema errors for doc ([] when valid)."""
    if doc is None:
        return ["document missing or not valid JSON"]
    errs = sorted(validator(name).iter_errors(doc), key=lambda e: list(e.absolute_path))
    return [f"{'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message}" for e in errs]


# --------------------------------------------------------------------------- helpers
def canonical_sha256(doc: object) -> str:
    return hashlib.sha256(
        json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def _get(doc: object, key: str):
    return doc.get(key) if isinstance(doc, dict) else None


def path_problem(rel: object, run_dir: Path) -> str | None:
    """Why rel is not a safe artifact path inside run_dir (None when it is)."""
    if not isinstance(rel, str) or not rel:
        return "path is not a non-empty string"
    if "\\" in rel:
        return f"{rel!r}: backslashes are not allowed"
    if rel.startswith("/") or re.match(r"^[A-Za-z]:", rel) or PurePosixPath(rel).is_absolute():
        return f"{rel!r}: absolute paths are not allowed"
    if ".." in PurePosixPath(rel).parts:
        return f"{rel!r}: path traversal ('..') is not allowed"
    try:
        resolved = (run_dir / rel).resolve()
        resolved.relative_to(run_dir.resolve())
    except ValueError:
        return f"{rel!r}: resolves outside the run directory"
    return None


class _Controls:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, cid: str, category: str, ok: bool, detail: str) -> bool:
        self.items.append(
            {"id": cid, "category": category, "status": "PASS" if ok else "FAIL", "detail": detail}
        )
        return ok


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9_.]+", "_", name.lower()).strip("_") or "check"


def aggregate_conclusion(check: dict) -> str:
    """A check's conclusion combined with its matrix cells: FAIL beats SKIPPED beats PASS."""
    seen = {check.get("conclusion")} | {c.get("conclusion") for c in check.get("matrix", [])}
    if "FAIL" in seen:
        return "FAIL"
    if "SKIPPED" in seen:
        return "SKIPPED"
    return "PASS"


# --------------------------------------------------------------------------- evaluate
def evaluate(
    policy: dict | None,
    provenance: dict | None,
    summary: dict | None,
    status: dict | None,
    run_dir: Path | None,
    run_root: Path | None,
    policy_sha256: str | None = None,
    evaluated_at: str | None = None,
) -> dict:
    """Evaluate one run. Never raises on bad input; returns a merge_gate_result dict."""
    c = _Controls()

    # ---- schema layer
    docs = {
        "governance_policy": policy,
        "provenance_status": provenance,
        "validation_summary": summary,
        "status_checks": status,
    }
    valid = {}
    for name, doc in docs.items():
        errs = schema_errors(doc, name)
        valid[name] = c.add(
            f"schema.{name}", "schema", not errs, "valid" if not errs else "; ".join(errs[:5])
        )

    # ---- contract: governance version on every input
    for name, doc in docs.items():
        gv = _get(doc, "governance_version")
        if gv is None:
            c.add(f"contract.{name}.governance_version", "contract", False, "governance_version missing")
        else:
            ok = gv in SUPPORTED_GOVERNANCE_VERSIONS
            c.add(
                f"contract.{name}.governance_version", "contract", ok,
                f"governance_version {gv!r}" + ("" if ok else f" not in {list(SUPPORTED_GOVERNANCE_VERSIONS)}"),
            )

    # ---- metadata: run id, commit sha, workflow url; consistent across inputs
    run_docs = {"provenance_status": provenance, "validation_summary": summary, "status_checks": status}
    run_ids = {k: _get(d, "run_id") for k, d in run_docs.items()}
    shas = {k: _get(d, "commit_sha") for k, d in run_docs.items()}
    bad_ids = [k for k, v in run_ids.items() if not (isinstance(v, str) and _RUN_ID.match(v))]
    c.add("metadata.run_id", "metadata", not bad_ids,
          "run_id present and well-formed" if not bad_ids else f"run_id missing or malformed in {bad_ids}")
    bad_shas = [k for k, v in shas.items() if not (isinstance(v, str) and _SHA40.match(v))]
    c.add("metadata.commit_sha", "metadata", not bad_shas,
          "commit_sha is a 40-char SHA" if not bad_shas else f"commit_sha missing or malformed in {bad_shas}")
    wurl = _get(provenance, "workflow_url")
    url_ok = isinstance(wurl, str) and bool(_WORKFLOW_URL.match(wurl)) and _strict_uri(wurl)
    c.add("metadata.workflow_url", "metadata", url_ok,
          "workflow_url is a GitHub Actions run URL" if url_ok else f"workflow_url invalid: {wurl!r}")
    consistent = len(set(run_ids.values())) == 1 and len(set(shas.values())) == 1
    c.add("metadata.consistency", "metadata", consistent,
          "all inputs name the same run and commit" if consistent
          else f"inputs disagree: run_id {run_ids}, commit_sha {shas}")

    policy_ok = valid["governance_policy"]
    run_id = run_ids["provenance_status"] if not bad_ids else None

    # ---- validation summary
    if policy_ok and valid["validation_summary"]:
        vp = policy["validation"]
        errs = check_counts(summary)
        c.add("validation.counts", "validation", not errs, "counts consistent" if not errs else "; ".join(errs))
        if vp["require_zero_failures"]:
            c.add("validation.failures", "validation", summary["failed"] == 0,
                  f"{summary['failed']} failed test(s)")
        if vp["require_all_p0_passed"]:
            c.add("validation.p0", "validation", summary["p0_passed"] == summary["p0_total"],
                  f"P0 {summary['p0_passed']}/{summary['p0_total']} passed")
        cov, need = summary["coverage_percent"], vp["min_coverage_percent"]
        c.add("validation.coverage", "validation", cov >= need, f"coverage {cov}% (minimum {need}%)")
        budget = vp["max_warnings"]
        c.add("validation.warnings", "validation", budget is None or summary["warnings"] <= budget,
              f"{summary['warnings']} warning(s), budget {'unlimited' if budget is None else budget}")

    # ---- status checks
    if policy_ok and valid["status_checks"]:
        by_name = {}
        for chk in status["checks"]:
            by_name.setdefault(chk["name"], []).append(chk)
        for name in policy["required_checks"]:
            cid = f"status_checks.{_slug(name)}"
            found = by_name.get(name)
            if not found:
                c.add(cid, "status_checks", False, f"required check {name!r} missing")
                continue
            agg = "PASS"
            for chk in found:
                a = aggregate_conclusion(chk)
                agg = "FAIL" if "FAIL" in (agg, a) else ("SKIPPED" if "SKIPPED" in (agg, a) else "PASS")
            cells = [f"{m['cell']}={m['conclusion']}" for chk in found for m in chk.get("matrix", [])]
            c.add(cid, "status_checks", agg == "PASS",
                  f"{name}: {agg}" + (f" (matrix: {', '.join(cells)})" if cells else ""))

    # ---- paths and artifact integrity
    manifest = None
    if run_dir is None or run_root is None:
        c.add("paths.run_dir", "paths", False, "no run directory given")
    elif policy_ok:
        try:
            rd = run_dir.resolve()
            inside = rd.parent == run_root.resolve() and rd.is_dir()
        except OSError:
            inside = False
        named = run_id is not None and run_dir.name == run_id
        c.add("paths.run_dir", "paths", inside and named,
              f"run directory {run_dir.name!r} under {policy['artifacts']['run_root']!r}"
              + ("" if named else f"; must be named after run_id {run_id!r}")
              + ("" if inside else "; not a directory directly under the run root"))
        if inside:
            manifest = _check_artifacts(c, policy, provenance, valid["provenance_status"], run_dir, run_id)

    # ---- provenance
    if policy_ok and valid["provenance_status"]:
        _check_provenance(c, policy, provenance, run_dir, manifest)

    controls = c.items
    reasons = [f"{x['id']}: {x['detail']}" for x in controls if x["status"] == "FAIL"]
    result = {
        "governance_version": GOVERNANCE_VERSION,
        "run_id": run_id,
        "commit_sha": shas["provenance_status"] if not bad_shas else None,
        "workflow_url": wurl if url_ok else None,
        "evaluated_at": evaluated_at or now_utc(),
        "policy_sha256": policy_sha256,
        "decision": "APPROVED" if not reasons else "BLOCKED",
        "controls": controls,
        "reasons": reasons,
    }
    return finalize(result)


def finalize(result: dict) -> dict:
    """Validate the result against its own schema; a result that fails is replaced
    by a minimal BLOCKED result, so a broken evaluator can never approve."""
    errs = schema_errors(result, "merge_gate_result")
    if not errs:
        return result
    detail = "merge_gate_result failed its schema: " + "; ".join(errs[:5])
    return {
        "governance_version": GOVERNANCE_VERSION,
        "run_id": None, "commit_sha": None, "workflow_url": None,
        "evaluated_at": now_utc(), "policy_sha256": None,
        "decision": "BLOCKED",
        "controls": [{"id": "schema.merge_gate_result", "category": "schema", "status": "FAIL",
                      "detail": detail[:2000]}],
        "reasons": [f"schema.merge_gate_result: {detail}"[:2000]],
    }


def _check_artifacts(c: _Controls, policy, provenance, prov_valid, run_dir: Path, run_id):
    mpath = _get(provenance, "manifest_path") or "manifest.json"
    prob = path_problem(mpath, run_dir)
    if prob:
        c.add("paths.manifest", "paths", False, prob)
        return None
    mfile = run_dir / mpath
    if not c.add("artifact.manifest_present", "artifact", mfile.is_file(), f"{mpath} present" if mfile.is_file() else f"{mpath} missing"):
        return None
    try:
        manifest = json.loads(mfile.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        c.add("schema.manifest", "schema", False, f"manifest not readable JSON: {e}")
        return None

    # path checks run on the raw manifest so a hostile path is named even when the schema also fails
    files = manifest.get("files") if isinstance(manifest, dict) else None
    entries = files if isinstance(files, list) else []
    bad_paths = [p for p in (path_problem(_get(e, "path"), run_dir) for e in entries) if p]
    c.add("paths.artifacts", "paths", not bad_paths,
          "all artifact paths inside the run directory" if not bad_paths else "; ".join(bad_paths[:5]))

    errs = schema_errors(manifest, "manifest")
    if not c.add("schema.manifest", "schema", not errs, "valid" if not errs else "; ".join(errs[:5])):
        return None
    if bad_paths:
        return None

    # manifest belongs to this run, lists every file, and nothing else is in the directory
    problems = []
    if manifest["run_id"] != run_id or manifest["commit_sha"] != _get(provenance, "commit_sha"):
        problems.append("manifest run_id/commit_sha do not match provenance")
    listed = {e["path"] for e in entries}
    if len(listed) != len(entries):
        problems.append("manifest lists a path more than once")
    for e in entries:
        f = run_dir / e["path"]
        if not f.is_file():
            problems.append(f"{e['path']} listed but missing")
        elif f.stat().st_size != e["bytes"]:
            problems.append(f"{e['path']} size {f.stat().st_size} != {e['bytes']}")
    unlisted_ok = {mpath, RESULT_NAME}
    # the Sigstore bundle signs the manifest, so it cannot be listed in it; trust its
    # path even when provenance fails its schema, as long as the path itself is safe
    bundle = _get(_get(provenance, "signature"), "bundle_path")
    if bundle and path_problem(bundle, run_dir) is None:
        unlisted_ok.add(bundle)
    on_disk = {p.relative_to(run_dir).as_posix() for p in run_dir.rglob("*") if p.is_file()}
    extra = sorted(on_disk - listed - unlisted_ok)
    if extra:
        problems.append(f"files not in manifest: {extra[:5]}")
    c.add("artifact.manifest_verified", "artifact", not problems,
          "manifest matches run directory" if not problems else "; ".join(problems[:5]))

    mismatched = [e["path"] for e in entries
                  if (run_dir / e["path"]).is_file() and file_sha256(run_dir / e["path"]) != e["sha256"]]
    c.add("artifact.sha256", "artifact", not mismatched,
          f"{len(entries)} file hash(es) verified" if not mismatched else f"SHA-256 mismatch: {mismatched[:5]}")

    missing_req = [r for r in policy["artifacts"]["required"]
                   if not (run_dir / r).is_file() or (r != mpath and r not in listed)]
    c.add("artifact.required_set", "artifact", not missing_req,
          "required artifacts present" if not missing_req else f"required artifacts missing: {missing_req}")
    return manifest


def _check_provenance(c: _Controls, policy, provenance, run_dir, manifest):
    pp = policy["provenance"]
    sig = provenance["signature"]
    if pp["require_signature"]:
        if not c.add("provenance.signature_present", "provenance", sig["present"],
                     "Sigstore bundle present" if sig["present"] else "signature missing"):
            pass
        else:
            problems = []
            if not sig["verified"]:
                problems.append("signature did not verify")
            if not sig["bundle_path"] or run_dir is None or not (run_dir / sig["bundle_path"]).is_file():
                problems.append(f"bundle file {sig['bundle_path']!r} not found in run directory")
            ident = sig["certificate_identity"] or ""
            try:
                ident_ok = re.fullmatch(pp["certificate_identity_regexp"], ident) is not None
            except re.error:
                ident_ok = False
            if not ident_ok:
                problems.append(f"certificate identity {ident!r} does not match policy")
            if sig["certificate_oidc_issuer"] != pp["certificate_oidc_issuer"]:
                problems.append(f"OIDC issuer {sig['certificate_oidc_issuer']!r} does not match policy")
            c.add("provenance.signature_valid", "provenance", not problems,
                  "signature verified for the expected workflow identity" if not problems else "; ".join(problems))
    if pp["require_history_validation"]:
        c.add("provenance.history", "provenance", provenance["history_validated"],
              "history validated" if provenance["history_validated"] else "history validation failed")
    if pp["require_environment_archive"]:
        env, want = provenance["environment_archive"], policy["artifacts"]["environment_archive"]
        listed = {e["path"] for e in manifest["files"]} if manifest else set()
        problems = []
        if not env["present"] or env["path"] != want:
            problems.append(f"provenance does not report {want!r}")
        if run_dir is None or not (run_dir / want).is_file():
            problems.append(f"{want!r} not in run directory")
        if manifest is None:
            problems.append("cannot confirm: manifest not verified")
        elif want not in listed:
            problems.append(f"{want!r} not listed in manifest")
        c.add("provenance.environment_archive", "provenance", not problems,
              f"{want} present and in manifest" if not problems else "; ".join(problems))

"""Check that the frozen HYDROGENESIS release is intact.

    python ci/verify_frozen_seal.py --root PATH --report seal_verification.json

PATH is a checkout of Hydrogenesi/Hydrogenesis at the sealed commit. The check
recomputes every file's SHA-256 against SHA256SUMS.txt, recomputes the master
hash of SHA256SUMS.txt against HYDROGENESIS_SEAL.md and the expected value
below, and confirms the checked-out commit. It reads files only; it changes
nothing.

Like verify_manifest.py and verify_run.py, it writes a JSON report with a
boolean "ok" and a list of errors in every case, then exits 0 if ok and 1 if
not, so merge_gate.py can read it.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

EXPECTED_COMMIT = "ec568bba96fa9f6a590f45368c5c558c07dcd5f3"
EXPECTED_SEAL = "2bf9b514e084d940fb360292934c41b51b091b9f2e0c09dbbbb708cf13f337b9"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check(root):
    errors = []
    observed = {"commit": None, "seal": None, "files_checked": 0}

    try:
        observed["commit"] = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        errors.append({"code": "commit_unreadable", "detail": str(exc)})
    if observed["commit"] and observed["commit"] != EXPECTED_COMMIT:
        errors.append({"code": "commit_mismatch", "detail": observed["commit"]})

    sums = root / "SHA256SUMS.txt"
    if not sums.is_file():
        errors.append({"code": "sums_missing", "detail": str(sums)})
        return observed, errors

    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        name = name[2:] if name.startswith("./") else name
        path = root / name
        observed["files_checked"] += 1
        if not path.is_file():
            errors.append({"code": "file_missing", "detail": name})
        elif sha256(path) != digest:
            errors.append({"code": "file_mismatch", "detail": name})

    observed["seal"] = sha256(sums)
    if observed["seal"] != EXPECTED_SEAL:
        errors.append({"code": "seal_mismatch", "detail": observed["seal"]})
    seal_doc = root / "HYDROGENESIS_SEAL.md"
    if not seal_doc.is_file() or f"Master hash: `{EXPECTED_SEAL}`" not in seal_doc.read_text(encoding="utf-8"):
        errors.append({"code": "seal_record_mismatch", "detail": "HYDROGENESIS_SEAL.md"})
    return observed, errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)

    observed, errors = check(args.root)
    report = {"tool": "verify_frozen_seal", "ok": not errors,
              "expected_commit": EXPECTED_COMMIT, "expected_seal": EXPECTED_SEAL,
              "observed": observed, "errors": errors}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("frozen HYDROGENESIS seal:", "HOLDS" if report["ok"] else "BROKEN",
          f"({observed['files_checked']} files, seal {observed['seal']})")
    for e in errors:
        print(f"  {e['code']}: {e['detail']}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

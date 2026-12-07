"""Check built release files against their manifest.

    python ci/verify_manifest.py manifest.json --dir dist [--report result.json]
                                 [--expect-version 7.1.0]

Checks, in order: the manifest exists, is valid JSON, and matches the schema
(manifest_version 1, package, version, files with path / sha256 / size); every
path is a plain file name (no folders, no "..", not absolute) and appears once;
every listed file exists with the listed size and SHA-256; and the folder holds
no file the manifest leaves out.

Exits 0 when everything matches and 1 on any failure. The --report file is
written in every case, before exiting, so CI can keep it even when the check
fails.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath, PureWindowsPath

SHA256 = re.compile(r"^[0-9a-f]{64}$")


def sha256_of(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


def schema_errors(manifest):
    errors = []
    if not isinstance(manifest, dict):
        return ["manifest is not a JSON object"]
    if manifest.get("manifest_version") != 1:
        errors.append("manifest_version must be 1")
    for key in ("package", "version"):
        if not isinstance(manifest.get(key), str) or not manifest.get(key):
            errors.append(f"{key} must be a non-empty string")
    if manifest.get("commit") is not None and not isinstance(manifest.get("commit"), str):
        errors.append("commit must be a string or null")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        errors.append("files must be a non-empty list")
        return errors
    for index, entry in enumerate(files):
        where = f"files[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{where} is not an object")
            continue
        if set(entry) != {"path", "sha256", "size"}:
            errors.append(f"{where} must have exactly path, sha256 and size")
        if not isinstance(entry.get("path"), str) or not entry.get("path"):
            errors.append(f"{where}.path must be a non-empty string")
        if not isinstance(entry.get("sha256"), str) or not SHA256.match(entry.get("sha256", "")):
            errors.append(f"{where}.sha256 must be 64 lowercase hex characters")
        size = entry.get("size")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            errors.append(f"{where}.size must be a non-negative integer")
    return errors


def is_plain_name(name):
    if name in ("", ".", ".."):
        return False
    for flavour in (PurePosixPath, PureWindowsPath):
        parsed = flavour(name)
        if parsed.is_absolute() or parsed.drive or len(parsed.parts) != 1:
            return False
    return True


def verify(manifest_path, directory, expect_version=None):
    errors = []

    def fail(code, detail, path=None):
        errors.append({"code": code, "path": path, "detail": detail})

    if not manifest_path.is_file():
        fail("manifest_missing", f"{manifest_path} does not exist")
        return errors, 0
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        fail("manifest_malformed", f"not valid JSON: {exc}")
        return errors, 0
    problems = schema_errors(manifest)
    if problems:
        for problem in problems:
            fail("schema_invalid", problem)
        return errors, 0
    if expect_version is not None and manifest["version"] != expect_version:
        fail("version_mismatch", f"manifest version {manifest['version']}, expected {expect_version}")

    if not directory.is_dir():
        fail("directory_missing", f"{directory} is not a directory")
        return errors, 0

    seen = set()
    checked = 0
    for entry in manifest["files"]:
        name = entry["path"]
        if not is_plain_name(name):
            fail("invalid_path", "path must be a plain file name in the folder", name)
            continue
        if name in seen:
            fail("duplicate_entry", "listed more than once", name)
            continue
        seen.add(name)
        target = directory / name
        if not target.is_file():
            fail("file_missing", "listed in the manifest but not in the folder", name)
            continue
        checked += 1
        size = target.stat().st_size
        if size != entry["size"]:
            fail("size_mismatch", f"size {size}, manifest says {entry['size']}", name)
        actual = sha256_of(target)
        if actual != entry["sha256"]:
            fail("sha256_mismatch", f"sha256 {actual}, manifest says {entry['sha256']}", name)

    manifest_resolved = manifest_path.resolve()
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.name not in seen and path.resolve() != manifest_resolved:
            fail("unlisted_file", "in the folder but not in the manifest", path.name)
    return errors, checked


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--dir", type=Path, default=None,
                        help="folder holding the files (default: the manifest's folder)")
    parser.add_argument("--report", type=Path, default=None, help="write a JSON result here")
    parser.add_argument("--expect-version", default=None)
    args = parser.parse_args(argv)

    directory = args.dir if args.dir is not None else args.manifest.parent
    errors, checked = verify(args.manifest, directory, args.expect_version)
    result = {
        "tool": "verify_manifest",
        "ok": not errors,
        "manifest": str(args.manifest),
        "directory": str(directory),
        "files_checked": checked,
        "errors": errors,
    }
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for error in errors:
        where = f" {error['path']}:" if error["path"] else ""
        print(f"FAIL {error['code']}:{where} {error['detail']}")
    print(f"{'ok' if not errors else 'FAILED'}: {checked} file(s) checked, {len(errors)} error(s)")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

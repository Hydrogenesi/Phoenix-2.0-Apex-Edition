"""Write a manifest of the built release files: name, SHA-256 and size.

    python ci/generate_manifest.py dist --out manifest.json [--commit SHA]

Every regular file directly inside the directory is listed (the manifest
itself is skipped if it is written there). The package version comes from
ci/golden.json, the single source of reference values. Exits 0 on success,
1 if the directory is missing or holds no files.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

PACKAGE = "cold-fold-engine"
MANIFEST_VERSION = 1
GOLDEN = Path(__file__).resolve().parent / "golden.json"


def sha256_of(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


def build_manifest(directory, commit=None, skip=None):
    version = json.loads(GOLDEN.read_text(encoding="utf-8"))["version"]
    files = []
    for path in sorted(directory.iterdir()):
        if not path.is_file() or (skip is not None and path.resolve() == skip):
            continue
        files.append({"path": path.name, "sha256": sha256_of(path), "size": path.stat().st_size})
    return {
        "manifest_version": MANIFEST_VERSION,
        "package": PACKAGE,
        "version": version,
        "commit": commit,
        "files": files,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("directory", type=Path, help="folder holding the built files, e.g. dist")
    parser.add_argument("--out", type=Path, required=True, help="where to write manifest.json")
    parser.add_argument("--commit", default=None, help="commit SHA the files were built from")
    args = parser.parse_args(argv)

    if not args.directory.is_dir():
        print(f"FAIL: {args.directory} is not a directory")
        return 1
    manifest = build_manifest(args.directory, args.commit, skip=args.out.resolve())
    if not manifest["files"]:
        print(f"FAIL: no files in {args.directory}")
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for entry in manifest["files"]:
        print(f"{entry['sha256']}  {entry['size']:>9}  {entry['path']}")
    print(f"wrote {args.out} ({len(manifest['files'])} files, version {manifest['version']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

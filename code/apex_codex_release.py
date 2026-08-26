"""
apex_codex_release.py — Versioned release folder for the Apex Codex
suite: a {bundle_dir}/v{date}-{seq}/ directory containing the Codex
outputs plus a release.json manifest (version, generated_at, real git
commit hash, and the list of included artifacts).

bundle_dir and which artifact groups to include (PDF / main Atlas HTML
/ Codex PNG+HTML) come from triad.toml's [release] section (see
triad_config.py) — defaults to "release" with everything included,
matching the prior always-flat, always-everything behavior.

Layout mirrors where apex_atlas.py actually generates each file
(apex_atlas.html and apex_codex.png at the top; apex_codex.html,
apex_atlas.pdf, and the JSON reports under ATLAS_DIR) rather than
flattening everything, so paths stay consistent with the rest of the
pipeline and with apex_codex_bundle.py's ZIP. The release folder's own
internal report subdirectory is always named "atlas" regardless of
ATLAS_DIR, for a stable, predictable release layout.

Usage:
    python3 apex_codex_release.py

Expects apex_atlas.py's other outputs to already exist. Missing files
are skipped with a printed warning rather than failing the release.

Creates {bundle_dir}/v{date}-{seq}/ in the current directory, auto-
incrementing {seq} if a release for today already exists.
"""

import glob
import json
import os
import shutil
from datetime import datetime, timezone

from apex_atlas_html import _git_commit_hash
from triad_config import (
    ATLAS_DIR,
    RELEASE_BUNDLE_DIR,
    RELEASE_INCLUDE_CODEX,
    RELEASE_INCLUDE_HTML,
    RELEASE_INCLUDE_PDF,
)


def _top_level_files() -> list:
    files = []
    if RELEASE_INCLUDE_HTML:
        files.append("apex_atlas.html")
    if RELEASE_INCLUDE_CODEX:
        files.append("apex_codex.png")
    return files


def _atlas_files() -> list:
    files = []
    if RELEASE_INCLUDE_CODEX:
        files.append(os.path.join(ATLAS_DIR, "apex_codex.html"))
    if RELEASE_INCLUDE_PDF:
        files.append(os.path.join(ATLAS_DIR, "apex_atlas.pdf"))
    return files


def _next_version() -> str:
    date_str = datetime.now(timezone.utc).strftime("%Y.%m.%d")
    existing = glob.glob(os.path.join(RELEASE_BUNDLE_DIR, f"v{date_str}-*"))
    seqs = []
    for path in existing:
        suffix = os.path.basename(path).rsplit("-", 1)[-1]
        if suffix.isdigit():
            seqs.append(int(suffix))
    next_seq = (max(seqs) + 1) if seqs else 1
    return f"v{date_str}-{next_seq:02d}"


def build_release() -> tuple:
    version = _next_version()
    release_dir = os.path.join(RELEASE_BUNDLE_DIR, version)
    atlas_out = os.path.join(release_dir, "atlas")
    os.makedirs(atlas_out, exist_ok=True)

    included = []
    skipped = []

    for path in _top_level_files():
        if os.path.exists(path):
            shutil.copy2(path, os.path.join(release_dir, os.path.basename(path)))
            included.append(os.path.basename(path))
        else:
            skipped.append(path)

    for path in _atlas_files() + sorted(glob.glob(os.path.join(ATLAS_DIR, "*.json"))):
        if os.path.exists(path):
            shutil.copy2(path, os.path.join(atlas_out, os.path.basename(path)))
            included.append(os.path.join("atlas", os.path.basename(path)))
        else:
            skipped.append(path)

    manifest = {
        "version": version,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "commit": _git_commit_hash(),
        "artifacts": included,
    }
    with open(os.path.join(release_dir, "release.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    return release_dir, included, skipped


def main() -> None:
    release_dir, included, skipped = build_release()
    for path in skipped:
        print(f"WARNING: {path} not found, skipped")
    print(f"Saved {release_dir}/ ({len(included)} artifacts + release.json)")


if __name__ == "__main__":
    main()

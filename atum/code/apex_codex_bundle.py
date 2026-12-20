"""
apex_codex_bundle.py — Bundle the whole Apex Codex suite into one ZIP:
apex_atlas.html, apex_codex.png, atlas/apex_codex.html,
atlas/apex_atlas.pdf, and every atlas/*.json report — the single file
you hand someone instead of pointing them at half a dozen outputs.

Usage:
    python3 apex_codex_bundle.py [outfile.zip]

Expects all of the above to already exist (apex_atlas.py runs this as
its final step, after everything else). Missing files are skipped with
a printed warning rather than failing the whole bundle.

Writes a ZIP file (default: apex_codex_bundle.zip).
"""

import glob
import os
import sys
import zipfile

from triad_config import ATLAS_DIR

FILES = [
    "apex_atlas.html",
    "apex_codex.png",
    os.path.join(ATLAS_DIR, "apex_codex.html"),
    os.path.join(ATLAS_DIR, "apex_atlas.pdf"),
]


def _atlas_json_files():
    return sorted(glob.glob(os.path.join(ATLAS_DIR, "*.json")))


def build_bundle(outfile: str) -> list:
    included = []
    skipped = []

    with zipfile.ZipFile(outfile, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in FILES + _atlas_json_files():
            if os.path.exists(path):
                zf.write(path, arcname=path)
                included.append(path)
            else:
                skipped.append(path)

    return included, skipped


def main() -> None:
    outfile = sys.argv[1] if len(sys.argv) > 1 else "apex_codex_bundle.zip"
    included, skipped = build_bundle(outfile)

    for path in skipped:
        print(f"WARNING: {path} not found, skipped")
    print(f"Saved {outfile} ({len(included)} files)")


if __name__ == "__main__":
    main()

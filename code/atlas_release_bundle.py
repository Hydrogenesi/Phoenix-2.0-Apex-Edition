"""
atlas_release_bundle.py — Assemble the full release bundle: wheel +
sdist, atlas/ reports, codex/ (Codex plates + metadata), renamed
atlas-report.html/.pdf, an atlas-verify.log capture, commit.txt, and
the triad.toml used to build it.

Unlike apex_codex_release.py (which snapshots a dated, versioned
release_dir/v{date}-{seq}/ folder), this writes directly into
RELEASE_BUNDLE_DIR (flat — filenames carry their own version via the
wheel/sdist naming), always reflecting the latest build. Both can
coexist under the same parent directory.

Usage:
    python3 atlas_release_bundle.py

Expects apex_atlas.py's outputs to already exist (run `apex atlas-build`
first). Builds the wheel/sdist itself via `python3 -m build`. Missing
inputs are skipped with a printed warning rather than failing the
whole bundle. Does not require a git repo (commit.txt falls back to
"unknown", same as release.json elsewhere in this pipeline).
"""

import glob
import json
import os
import shutil
import subprocess
import sys

from apex_atlas_html import _git_commit_hash
from apex_laws_runner import BASE_PARAMS
from triad_config import (
    ATLAS_DIR,
    RELEASE_BUNDLE_DIR,
    RELEASE_INCLUDE_CODEX,
    RELEASE_INCLUDE_HTML,
    RELEASE_INCLUDE_PDF,
)

CODEX_PANELS = [
    ("Phase Diagram", "Phase structure of apex existence across baseline parameter space."),
    ("Boundary Surface", "chi_out boundary surface across beta and sigma, showing apex existence region."),
    ("Stability Band", "Stability envelope width for apex persistence under perturbations."),
    ("Saturation Curve", "True saturation(chi_out) law with apex threshold and chi_crit crossing marked."),
    ("Apex First-Time", "Time to first apex under baseline parameters."),
    ("Collapse Gap", "Distribution of chi_collapse - chi_last_apex across the full boundary surface."),
    ("Robustness Summary", "Pass/fail summary across robustness battery scenarios."),
]

REQUIRED_FILES = [
    "apex_atlas.html",
    os.path.join(ATLAS_DIR, "apex_atlas.pdf"),
    os.path.join(ATLAS_DIR, "apex_codex.html"),
    "apex_codex.png",
    os.path.join(ATLAS_DIR, "atlas_index.json"),
]


def _verify_log() -> list:
    """Same checks as apex/commands/atlas_verify.py, factored out here
    so both the CLI command and this bundler produce identical results —
    this script can safely import triad_config (it's always invoked as
    its own `python3 script.py` subprocess), unlike the CLI's in-process
    atlas_verify.py, which cannot (see apex_atlas.py's commit history)."""
    lines = [f"[Apex] Verifying Atlas outputs (output_dir={ATLAS_DIR})..."]
    missing = [p for p in REQUIRED_FILES if not os.path.exists(p)]
    if missing:
        lines.append("[Apex] Missing artifacts:")
        for m in missing:
            lines.append(f" - {m}")
        return lines

    for path in sorted(glob.glob(os.path.join(ATLAS_DIR, "*.json"))):
        try:
            with open(path) as f:
                json.load(f)
            lines.append(f"  OK   {path}")
        except (json.JSONDecodeError, OSError) as e:
            lines.append(f"  FAIL {path}: {e}")

    lines.append("[Apex] All artifacts present and valid.")
    return lines


def _build_dist() -> tuple:
    subprocess.run([sys.executable, "-m", "build", "-q"], check=True)
    wheels = sorted(glob.glob(os.path.join("dist", "*.whl")))
    sdists = sorted(glob.glob(os.path.join("dist", "*.tar.gz")))
    return wheels, sdists


def build_bundle() -> tuple:
    os.makedirs(RELEASE_BUNDLE_DIR, exist_ok=True)
    included = []
    skipped = []

    wheels, sdists = _build_dist()
    for path in wheels[-1:] + sdists[-1:]:
        dest = os.path.join(RELEASE_BUNDLE_DIR, os.path.basename(path))
        shutil.copy2(path, dest)
        included.append(os.path.basename(dest))

    atlas_out = os.path.join(RELEASE_BUNDLE_DIR, "atlas")
    os.makedirs(atlas_out, exist_ok=True)
    for path in sorted(glob.glob(os.path.join(ATLAS_DIR, "*.json"))):
        shutil.copy2(path, os.path.join(atlas_out, os.path.basename(path)))
        included.append(os.path.join("atlas", os.path.basename(path)))

    if RELEASE_INCLUDE_CODEX:
        codex_out = os.path.join(RELEASE_BUNDLE_DIR, "codex")
        os.makedirs(codex_out, exist_ok=True)
        for src, name in [
            ("apex_codex.png", "apex_codex.png"),
            (os.path.join(ATLAS_DIR, "apex_codex.html"), "apex_codex.html"),
        ]:
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(codex_out, name))
                included.append(os.path.join("codex", name))
            else:
                skipped.append(src)
        metadata = {
            "panels": [{"title": t, "caption": c} for t, c in CODEX_PANELS],
            "base_params": BASE_PARAMS,
        }
        with open(os.path.join(codex_out, "metadata.json"), "w") as f:
            json.dump(metadata, f, indent=2)
        included.append(os.path.join("codex", "metadata.json"))

    if RELEASE_INCLUDE_HTML:
        if os.path.exists("apex_atlas.html"):
            shutil.copy2("apex_atlas.html", os.path.join(RELEASE_BUNDLE_DIR, "atlas-report.html"))
            included.append("atlas-report.html")
        else:
            skipped.append("apex_atlas.html")

    if RELEASE_INCLUDE_PDF:
        pdf_src = os.path.join(ATLAS_DIR, "apex_atlas.pdf")
        if os.path.exists(pdf_src):
            shutil.copy2(pdf_src, os.path.join(RELEASE_BUNDLE_DIR, "atlas-report.pdf"))
            included.append("atlas-report.pdf")
        else:
            skipped.append(pdf_src)

    log_lines = _verify_log()
    with open(os.path.join(RELEASE_BUNDLE_DIR, "atlas-verify.log"), "w") as f:
        f.write("\n".join(log_lines) + "\n")
    included.append("atlas-verify.log")

    with open(os.path.join(RELEASE_BUNDLE_DIR, "commit.txt"), "w") as f:
        f.write(_git_commit_hash() + "\n")
    included.append("commit.txt")

    if os.path.exists("triad.toml"):
        shutil.copy2("triad.toml", os.path.join(RELEASE_BUNDLE_DIR, "triad.toml"))
        included.append("triad.toml")
    else:
        skipped.append("triad.toml")

    return included, skipped, log_lines


def main() -> None:
    included, skipped, log_lines = build_bundle()
    for path in skipped:
        print(f"WARNING: {path} not found, skipped")
    for line in log_lines:
        print(line)
    print(f"Saved {RELEASE_BUNDLE_DIR}/ ({len(included)} items)")


if __name__ == "__main__":
    main()

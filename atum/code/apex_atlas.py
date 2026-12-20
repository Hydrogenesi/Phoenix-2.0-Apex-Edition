"""
apex_atlas.py — Apex Atlas: one command that regenerates every diagram
and report for the Triad apex-formation model.

Usage:
    python3 apex_atlas.py

Run from the code/ directory. Writes JSON reports into ATLAS_DIR (see
triad_config.py / triad.toml — defaults to "atlas") plus an
atlas_index.json listing every output, and PNG/Markdown outputs
alongside the scripts that produce them (their own default paths).

build_atlas() is also importable (used by the apex/ CLI package's
`build` command) so the pipeline can be driven without shelling back
out to this script.
"""

import glob
import json
import os
import shutil
import subprocess

from triad_config import ATLAS_DIR, CLEAN_RUNS, VERBOSE


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def run(cmd, cwd="."):
    if VERBOSE:
        print(f"$ {cmd}")
    subprocess.run(cmd, shell=True, check=True, cwd=cwd)


def cleanup_run_dirs():
    for path in glob.glob("runs_*"):
        if os.path.isdir(path):
            shutil.rmtree(path)


def build_atlas(with_bundle: bool = True, with_release: bool = True) -> None:
    ensure_dir(ATLAS_DIR)

    # 1) Apex Laws core runners
    run(f"python3 apex_laws_runner.py > {ATLAS_DIR}/apex_laws.json")
    run(f"python3 robustness_battery.py > {ATLAS_DIR}/robustness_battery.json")

    # 2) Critical point + full boundary surface
    run(f"python3 critical_boundary.py > {ATLAS_DIR}/critical_boundary.json")
    run(f"python3 full_boundary_surface.py > {ATLAS_DIR}/full_boundary_surface.json")

    # 3) Visualizations (headless-compatible)
    run("python3 phase_diagram.py")
    run("python3 stability_band_viz.py")
    run("python3 boundary_surface_viz.py")

    # 4) JSON Apex Laws report
    run(f"python3 apex_report.py > {ATLAS_DIR}/apex_report.json")

    # 5) Markdown Apex Laws report
    run("python3 apex_law_report.py")

    # 6) Multi-panel visual summary PNG (needs ATLAS_DIR/*.json + the PNGs
    # from step 3, so it must run after steps 1-4; must also run before
    # steps 7-9, which embed it)
    run("python3 apex_codex_figure.py")

    # 7) Multi-panel HTML Codex (the webpage version of the PNG above:
    # same seven panels, inline SVG for the four analytic ones)
    run("python3 apex_codex_html.py")

    # 8) PDF export (matplotlib PdfPages — no new dependency)
    run("python3 apex_atlas_pdf.py")

    # 9) Self-contained HTML export (embeds the PNGs above, including
    # apex_codex.png from step 6, as base64 — must run after all of them)
    run("python3 apex_atlas_html.py")

    # 10) Simple atlas index
    index = {
        "apex_laws": f"{ATLAS_DIR}/apex_laws.json",
        "robustness_battery": f"{ATLAS_DIR}/robustness_battery.json",
        "critical_boundary": f"{ATLAS_DIR}/critical_boundary.json",
        "full_boundary_surface": f"{ATLAS_DIR}/full_boundary_surface.json",
        "apex_report": f"{ATLAS_DIR}/apex_report.json",
        "apex_law_report_md": "apex_law_report.md",
        "apex_atlas_html": "apex_atlas.html",
        "apex_atlas_pdf": f"{ATLAS_DIR}/apex_atlas.pdf",
        "apex_codex_png": "apex_codex.png",
        "apex_codex_html": f"{ATLAS_DIR}/apex_codex.html",
        "phase_diagram_png": "phase_diagram.png",
        "stability_band_png": "stability_band.png",
        "boundary_surface_png": "boundary_surface.png",
    }
    with open(os.path.join(ATLAS_DIR, "atlas_index.json"), "w") as f:
        json.dump(index, f, indent=2)

    # 11) Single-file ZIP bundle of the whole Codex suite
    if with_bundle:
        run("python3 apex_codex_bundle.py")

    # 12) Versioned release folder + release.json manifest
    if with_release:
        run("python3 apex_codex_release.py")

    # Every run_sim() call writes its own outdir (runs_apex,
    # runs_phase_beta_..., runs_full_boundary_...); the boundary sweeps
    # alone generate thousands of these. None of the individual scripts
    # clean them up, so the atlas does it once at the end — unless
    # triad.toml's [atlas].clean_runs is set to false.
    if CLEAN_RUNS:
        cleanup_run_dirs()


def main():
    build_atlas()


if __name__ == "__main__":
    main()

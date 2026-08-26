"""
apex_atlas.py — Apex Atlas: one command that regenerates every diagram
and report for the Triad apex-formation model.

Runs each existing tool as a subprocess (so every tool stays usable
standalone) and collects their outputs into one directory:

  - apex_law_report.py       -> apex_law_report.md
  - apex_report.py           -> apex_report.json
  - robustness_battery.py    -> robustness_battery.json
  - critical_point_detection.py -> critical_point_detection.json
  - phase_diagram.py         -> phase_diagram.png
  - stability_band_viz.py    -> stability_band.png
  - full_boundary_surface.py -> full_boundary_surface.json
  - boundary_surface_viz.py  -> boundary_surface.png

Usage:
    python3 apex_atlas.py [outdir]

Writes all outputs into outdir (default: atlas_out/), created if
missing. Reports success/failure and elapsed time per step; a failure
in one step does not stop the others.
"""

import os
import shutil
import subprocess
import sys
import time

CODE_DIR = os.path.dirname(os.path.abspath(__file__))


def _run(name, args=None, capture_json_to=None, outdir="."):
    script_path = os.path.join(CODE_DIR, name)
    cmd = [sys.executable, script_path] + (args or [])
    start = time.monotonic()
    result = subprocess.run(cmd, cwd=outdir, capture_output=True, text=True)
    elapsed = time.monotonic() - start

    ok = result.returncode == 0
    if ok and capture_json_to:
        with open(os.path.join(outdir, capture_json_to), "w") as f:
            f.write(result.stdout)

    return {
        "step": name,
        "ok": ok,
        "elapsed_s": round(elapsed, 3),
        "stderr_tail": result.stderr[-500:] if not ok else "",
    }


def _cleanup_run_dirs(outdir):
    for entry in os.listdir(outdir):
        path = os.path.join(outdir, entry)
        if entry.startswith("runs_") and os.path.isdir(path):
            shutil.rmtree(path)


def build_atlas(outdir="atlas_out"):
    os.makedirs(outdir, exist_ok=True)

    steps = [
        _run("apex_law_report.py", ["apex_law_report.md"], outdir=outdir),
        _run("apex_report.py", capture_json_to="apex_report.json", outdir=outdir),
        _run("robustness_battery.py", capture_json_to="robustness_battery.json", outdir=outdir),
        _run("critical_point_detection.py", capture_json_to="critical_point_detection.json", outdir=outdir),
        _run("phase_diagram.py", ["phase_diagram.png"], outdir=outdir),
        _run("stability_band_viz.py", ["stability_band.png"], outdir=outdir),
        _run("full_boundary_surface.py", outdir=outdir),
        _run("boundary_surface_viz.py", ["full_boundary_surface.json", "boundary_surface.png"], outdir=outdir),
    ]

    _cleanup_run_dirs(outdir)
    return steps


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "atlas_out"
    steps = build_atlas(outdir)

    print(f"Apex Atlas -> {os.path.abspath(outdir)}")
    print(f"{'Step':<32} {'Status':<8} {'Time':>8}")
    print("-" * 52)
    all_ok = True
    for s in steps:
        status = "OK" if s["ok"] else "FAILED"
        all_ok = all_ok and s["ok"]
        print(f"{s['step']:<32} {status:<8} {s['elapsed_s']:>7.2f}s")
        if not s["ok"]:
            print(f"    stderr: {s['stderr_tail']}")

    print()
    print("All steps succeeded." if all_ok else "Some steps FAILED — see above.")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()

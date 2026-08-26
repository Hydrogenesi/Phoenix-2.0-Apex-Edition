"""
apex_atlas_pdf.py — PDF export of the Apex Atlas: a multi-page PDF
combining the physics narrative, the Summary and Critical Points
tables, the Apex Codex multi-panel figure, and Provenance.

Usage:
    python3 apex_atlas_pdf.py [outfile.pdf]

Expects apex_codex.png to already exist (apex_atlas.py runs this step
after apex_codex_figure.py). Uses matplotlib's PdfPages rather than a
browser-based HTML-to-PDF conversion, so it adds no new dependency
beyond what the rest of this codebase already uses.

Writes a PDF (default: atlas/apex_atlas.pdf).
"""

import os
import sys
import textwrap
from datetime import datetime, timezone

import matplotlib

matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from apex_atlas_html import _git_commit_hash
from apex_law_report import check_boundary_flatness
from apex_laws_runner import (
    BASE_PARAMS,
    run_apex,
    run_convergence_envelope,
    run_fixed_point,
    run_stability_band,
)
from critical_point_detection import run_all_critical_points
from model import apex_dynamics_params
from triad_config import ATLAS_DIR

NARRATIVE_TEXT = (
    "The Apex Dynamo models how a localized structure, the apex, forms, "
    "stabilizes, and persists under a stream of reseed events. "
    "E_max(t) = saturation * (1 - exp(-growth_rate * t / damping)), where "
    "saturation = 14 * (1 - 0.5 * chi_out), growth_rate = 0.15 + 0.85 * beta, "
    "and damping = 1 + 3 * sigma. An apex is 'formed' once E_max crosses a "
    "fixed threshold of 10.0.\n\n"
    "chi_out decides whether an apex exists at all (saturation crosses the "
    "threshold at chi_out ~= 0.5714); beta and sigma only decide how quickly "
    "it gets there; mu decides nothing about the apex once formed, since it "
    "does not appear in the formula at all."
)


def _status(passed: bool) -> str:
    return "PASS" if passed else "FAIL"


def _wrap(text: str, width: int = 95) -> str:
    return "\n".join(
        textwrap.fill(line, width=width) if line else ""
        for line in str(text).split("\n")
    )


def _add_text_page(pdf, title, paragraphs):
    fig = plt.figure(figsize=(8.5, 11))
    fig.text(0.08, 0.94, title, fontsize=18, fontweight="bold", va="top")
    y = 0.87
    for para in paragraphs:
        wrapped = _wrap(para)
        fig.text(0.08, y, wrapped, fontsize=10, va="top", family="monospace")
        y -= 0.045 * (wrapped.count("\n") + 2) + 0.03
    pdf.savefig(fig)
    plt.close(fig)


def _add_table_page(pdf, title, col_labels, rows):
    fig, ax = plt.subplots(figsize=(11, 8.5))
    ax.axis("off")
    ax.set_title(title, fontsize=16, fontweight="bold", loc="left")
    wrapped_rows = [[_wrap(str(cell), width=40) for cell in row] for row in rows]
    table = ax.table(cellText=wrapped_rows, colLabels=col_labels, loc="center", cellLoc="left")
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 2.2)
    pdf.savefig(fig)
    plt.close(fig)


def _add_image_page(pdf, title, image_path):
    fig = plt.figure(figsize=(11, 11))
    if os.path.exists(image_path):
        img = mpimg.imread(image_path)
        ax = fig.add_axes((0, 0, 1, 0.95))
        ax.imshow(img)
        ax.axis("off")
        fig.suptitle(title, fontsize=16)
    else:
        fig.text(0.5, 0.5, f"{image_path} not found", ha="center")
    pdf.savefig(fig)
    plt.close(fig)


def build_pdf(outfile: str) -> None:
    outdir = os.path.dirname(outfile)
    if outdir:
        os.makedirs(outdir, exist_ok=True)

    apex = run_apex(BASE_PARAMS)
    fixed_point = run_fixed_point(BASE_PARAMS)
    convergence = run_convergence_envelope(BASE_PARAMS)
    stability = run_stability_band(BASE_PARAMS)
    critical_points = run_all_critical_points()
    boundary = check_boundary_flatness()
    dynamics = apex_dynamics_params(BASE_PARAMS)

    all_pass = (
        apex["apex_exists"]
        and fixed_point["apex_irreversible"]
        and convergence["passed"]
        and stability["band_ok"]
    )

    with PdfPages(outfile) as pdf:
        _add_text_page(pdf, "Apex Atlas Report", [
            f"Generated: {datetime.now(timezone.utc).isoformat()}",
            f"Overall: {_status(all_pass)}",
            f"Base parameters: {BASE_PARAMS}",
            f"growth_rate={dynamics['growth_rate']:.4f}  saturation={dynamics['saturation']:.4f}  "
            f"damping={dynamics['damping']:.4f}  time_constant={dynamics['time_constant']:.4f}",
            "",
            NARRATIVE_TEXT,
        ])

        summary_rows = [
            ["Apex", _status(apex["apex_exists"]),
             f"first formed at t={apex['apex_first_time']}, {apex['n_apex_pts']} apex points"],
            ["Apex Fixed-Point", _status(fixed_point["apex_irreversible"]), fixed_point["interpretation"]],
            ["Convergence Envelope", _status(convergence["passed"]),
             f"E_max stayed >= {convergence['threshold']:.4f} for final {convergence['T_persist']} time units"],
            ["Stability Band", _status(stability["band_ok"]),
             f"{len(stability['samples'])} jittered seeds, all "
             f"{'consistent' if stability['band_ok'] else 'NOT all consistent'}"],
        ]
        _add_table_page(pdf, "Summary", ["Law", "Status", "Detail"], summary_rows)

        cp_rows = []
        for param, result in critical_points.items():
            cv = result["critical_value"]
            cp_rows.append([
                param,
                str(result["bracket"]),
                f"{cv:.6f}" if cv is not None else "none found",
                result["note"],
            ])
        _add_table_page(pdf, "Critical Points", ["Parameter", "Bracket", "Critical Value", "Note"], cp_rows)

        boundary_rows = [
            [s["beta"], s["sigma"], f"{s['chi_crit']:.6f}" if s["chi_crit"] is not None else "none"]
            for s in boundary["samples"]
        ]
        _add_table_page(pdf, "Boundary Surface (spot-check)", ["beta", "sigma", "chi_crit"], boundary_rows)

        _add_image_page(pdf, "Apex Codex Multi-Panel Figure", "apex_codex.png")

        commit_hash = _git_commit_hash()
        _add_text_page(pdf, "Provenance", [
            f"Commit Hash: {commit_hash}",
            f"Generated: {datetime.now(timezone.utc).isoformat()}",
            "Model Version: model.py (parameter-sensitive saturation)",
            "Atlas Runner: apex_atlas.py",
            "PDF Generator: apex_atlas_pdf.py",
        ])

    print(f"Saved {outfile}")


def main() -> None:
    outfile = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ATLAS_DIR, "apex_atlas.pdf")
    build_pdf(outfile)


if __name__ == "__main__":
    main()

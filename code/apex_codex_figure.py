"""
apex_codex_figure.py — Multi-panel visual summary of the Apex Codex:
loads the Atlas JSON outputs and PNGs, generates the missing curves
(saturation vs chi_out, apex_first_time, boundary gap histogram,
robustness pass/fail), and arranges everything into a 3x3 grid as one
PNG.

Usage:
    python3 apex_codex_figure.py [outfile.png]

Expects atlas/apex_laws.json, atlas/full_boundary_surface.json,
atlas/robustness_battery.json, and phase_diagram.png /
boundary_surface.png / stability_band.png to already exist (apex_atlas.py
runs this as its final step, after generating all of them).

Writes a PNG (default: apex_codex.png).
"""

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from apex_laws_runner import BASE_PARAMS
from model import apex_dynamics_params
from triad_config import ATLAS_DIR

CHI_CRIT = 2.0 * (1.0 - 10.0 / 14.0)  # closed-form apex threshold crossing


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def load_png(path):
    return Image.open(path)


def plot_saturation_curve(ax, params):
    """saturation = 14*(1 - 0.5*chi_out) is the model's real formula —
    it depends only on chi_out, not mu/beta/sigma (see model.py's
    apex_dynamics_params); those only affect timing, not the ceiling."""
    chi_vals = np.linspace(0.0, 1.0, 200)
    sat = np.array([
        apex_dynamics_params({**params, "chi_out": c})["saturation"] for c in chi_vals
    ])
    ax.plot(chi_vals, sat, color="purple")
    ax.axhline(10.0, color="gray", linestyle="--", linewidth=1, label="apex_threshold")
    ax.axvline(CHI_CRIT, color="red", linestyle=":", linewidth=1, label=f"chi_crit~={CHI_CRIT:.4f}")
    ax.set_title("Saturation Curve")
    ax.set_xlabel("chi_out")
    ax.set_ylabel("saturation")
    ax.legend(fontsize=7)


def plot_apex_first_time(ax, apex_json):
    aft = apex_json["Apex"]["apex_first_time"]
    ax.bar(["baseline"], [aft], color="steelblue")
    ax.set_title("Apex First-Time")
    ax.set_ylabel("time")


def plot_n_apex_collapse(ax, boundary_json):
    chi_last = [d["chi_last_apex"] for d in boundary_json["FullBoundarySurface"]]
    chi_collapse = [d["chi_collapse"] for d in boundary_json["FullBoundarySurface"]]
    gap = np.array(chi_collapse) - np.array(chi_last)
    ax.hist(gap, bins=20, color="darkred")
    ax.set_title("chi_out Boundary Gap (chi_collapse - chi_last_apex)")
    ax.set_xlabel("gap")
    ax.set_ylabel("count")


def _robustness_pass_summary(robustness_json):
    def all_pass(rows, require_apex=True):
        if require_apex:
            return all(r["apex_exists"] and r["persistence_passed"] for r in rows)
        return all(r["persistence_passed"] for r in rows)

    return {
        "Noise": all_pass(robustness_json["Noise"]),
        "SigmaSweep": all_pass(robustness_json["SigmaSweep"]),
        "BetaSweep": all_pass(robustness_json["BetaSweep"]),
        # chi_out=0.7 is expected to fail apex_exists (that's the phase
        # boundary, not a bug) — only persistence is required to pass here.
        "ChiSweep": all_pass(robustness_json["ChiSweep"], require_apex=False),
        "MuDrop": robustness_json["MuDrop"]["apex_irreversible"],
    }


def plot_robustness_summary(ax, robustness_json):
    summary = _robustness_pass_summary(robustness_json)
    tests = list(summary.keys())
    vals = [1 if summary[t] else 0 for t in tests]
    ax.bar(tests, vals, color="green")
    ax.set_title("Robustness Summary")
    ax.set_ylabel("pass=1 fail=0")
    ax.set_ylim(0, 1.2)
    ax.set_xticks(range(len(tests)))
    ax.set_xticklabels(tests, rotation=45, ha="right")


def embed_png(ax, pil_img, title):
    ax.imshow(pil_img)
    ax.axis("off")
    ax.set_title(title)


def main():
    outfile = sys.argv[1] if len(sys.argv) > 1 else "apex_codex.png"

    apex_json = load_json(f"{ATLAS_DIR}/apex_laws.json")
    boundary_json = load_json(f"{ATLAS_DIR}/full_boundary_surface.json")
    robustness_json = load_json(f"{ATLAS_DIR}/robustness_battery.json")

    phase_png = load_png("phase_diagram.png")
    boundary_png = load_png("boundary_surface.png")
    stability_png = load_png("stability_band.png")

    fig = plt.figure(figsize=(18, 18))
    gs = gridspec.GridSpec(3, 3, figure=fig, wspace=0.25, hspace=0.35)

    embed_png(fig.add_subplot(gs[0, 0]), phase_png, "Phase Diagram")
    embed_png(fig.add_subplot(gs[0, 1]), boundary_png, "Boundary Surface")
    embed_png(fig.add_subplot(gs[0, 2]), stability_png, "Stability Band")

    plot_saturation_curve(fig.add_subplot(gs[1, 0]), BASE_PARAMS)
    plot_apex_first_time(fig.add_subplot(gs[1, 1]), apex_json)
    plot_n_apex_collapse(fig.add_subplot(gs[1, 2]), boundary_json)

    plot_robustness_summary(fig.add_subplot(gs[2, 1]), robustness_json)

    fig.suptitle("Apex Codex — Multi-Panel Visual Summary", fontsize=24)
    fig.savefig(outfile, dpi=150, bbox_inches="tight")
    print(f"Saved {outfile}")


if __name__ == "__main__":
    main()

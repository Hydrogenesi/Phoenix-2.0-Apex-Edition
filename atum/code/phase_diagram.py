"""
phase_diagram.py — Apex existence phase diagram over (beta, sigma).

Usage:
    python3 phase_diagram.py [outfile.png]

Saves a PNG (default: phase_diagram.png) since this may run headless.
"""

import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from model import run_sim

# Parameter ranges for the phase diagram
BETA_RANGE = np.linspace(0.4, 1.2, 20)
SIGMA_RANGE = np.linspace(0.05, 0.35, 20)

BASE = {
    "eta": 0.05,
    "chi_out": 0.5,
    "mu": 1.0,
    "Tmax": 1500.0,
    "dt": 0.01,
}


def apex_exists(sim):
    return sim["apex_first_time"] is not None and sim["n_apex_pts"] > 0


def compute_phase_grid():
    grid = np.zeros((len(BETA_RANGE), len(SIGMA_RANGE)))
    for i, beta in enumerate(BETA_RANGE):
        for j, sigma in enumerate(SIGMA_RANGE):
            params = dict(BASE)
            params["beta"] = beta
            params["sigma"] = sigma
            sim = run_sim(params, outdir=f"runs_phase_beta_{beta}_sigma_{sigma}")
            grid[i, j] = 1.0 if apex_exists(sim) else 0.0
    return grid


def plot_phase(grid, outfile):
    plt.figure(figsize=(8, 6))
    plt.imshow(
        grid,
        origin="lower",
        extent=[
            SIGMA_RANGE.min(),
            SIGMA_RANGE.max(),
            BETA_RANGE.min(),
            BETA_RANGE.max(),
        ],
        aspect="auto",
        cmap="viridis",
    )
    plt.colorbar(label="Apex Exists (1=yes, 0=no)")
    plt.xlabel("sigma")
    plt.ylabel("beta")
    plt.title("Apex Phase Diagram (beta vs sigma)")
    plt.savefig(outfile)
    print(f"Saved {outfile}")


if __name__ == "__main__":
    outfile = sys.argv[1] if len(sys.argv) > 1 else "phase_diagram.png"
    grid = compute_phase_grid()
    plot_phase(grid, outfile)

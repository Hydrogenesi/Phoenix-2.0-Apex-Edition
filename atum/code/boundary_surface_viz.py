"""
boundary_surface_viz.py — Plot the chi_out critical boundary produced
by full_boundary_surface.py.

Usage:
    python3 boundary_surface_viz.py [surface.json] [outfile.png]

Saves a PNG (default: boundary_surface.png) since this may run headless.
"""

import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import json


def load_surface(path="full_boundary_surface.json"):
    with open(path, "r") as f:
        data = json.load(f)["FullBoundarySurface"]
    return data


def plot_surface(data, outfile):
    betas = np.array([d["beta"] for d in data])
    sigmas = np.array([d["sigma"] for d in data])
    chi_crit = np.array([d["chi_last_apex"] for d in data])

    plt.figure(figsize=(8, 6))
    sc = plt.scatter(sigmas, betas, c=chi_crit, cmap="viridis")
    plt.colorbar(sc, label="chi_out critical")
    plt.xlabel("sigma")
    plt.ylabel("beta")
    plt.title("Full χ_out × β × σ Apex Boundary Surface")
    plt.grid(True)
    plt.savefig(outfile)
    print(f"Saved {outfile}")


if __name__ == "__main__":
    surface_path = sys.argv[1] if len(sys.argv) > 1 else "full_boundary_surface.json"
    outfile = sys.argv[2] if len(sys.argv) > 2 else "boundary_surface.png"
    data = load_surface(surface_path)
    plot_surface(data, outfile)

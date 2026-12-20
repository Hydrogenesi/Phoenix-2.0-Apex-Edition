"""
full_boundary_surface.py — Full 3-D chi_out boundary sweep: for each
(beta, sigma) on a finer grid, walk chi_out and record both the last
chi_out with an apex and the first chi_out where it collapses.

Usage:
    python3 full_boundary_surface.py
"""

import json

import numpy as np

from model import run_sim

# Parameter ranges for full 3-D boundary sweep
BETA_RANGE = np.linspace(0.4, 1.2, 12)
SIGMA_RANGE = np.linspace(0.05, 0.35, 12)
CHI_RANGE = np.linspace(0.30, 0.80, 60)

BASE = {
    "eta": 0.05,
    "mu": 1.0,
    "Tmax": 1500.0,
    "dt": 0.01,
}


def apex_exists(sim):
    return sim["apex_first_time"] is not None and sim["n_apex_pts"] > 0


def sweep_boundary():
    surface = []
    for beta in BETA_RANGE:
        for sigma in SIGMA_RANGE:
            last_apex = None
            collapse_point = None
            for chi in CHI_RANGE:
                params = dict(BASE)
                params["beta"] = beta
                params["sigma"] = sigma
                params["chi_out"] = chi

                sim = run_sim(params, outdir=f"runs_full_boundary_b{beta:.3f}_s{sigma:.3f}_c{chi:.3f}")

                if apex_exists(sim):
                    last_apex = chi
                else:
                    collapse_point = chi
                    break

            surface.append({
                "beta": float(beta),
                "sigma": float(sigma),
                "chi_last_apex": float(last_apex) if last_apex is not None else None,
                "chi_collapse": float(collapse_point) if collapse_point is not None else None,
            })

    return surface


def main():
    boundary_surface = sweep_boundary()
    out = {"FullBoundarySurface": boundary_surface}
    with open("full_boundary_surface.json", "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

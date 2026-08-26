"""
critical_boundary.py — Map the chi_out critical boundary across the
(beta, sigma) grid: for each (beta, sigma), walk chi_out and find the
last value at which an apex still forms.

Usage:
    python3 critical_boundary.py
"""

import json

import numpy as np

from model import run_sim

BETA_RANGE = np.linspace(0.4, 1.2, 10)
SIGMA_RANGE = np.linspace(0.05, 0.35, 10)
CHI_RANGE = np.linspace(0.3, 0.8, 50)

BASE = {
    "eta": 0.05,
    "mu": 1.0,
    "Tmax": 1500.0,
    "dt": 0.01,
}


def apex_exists(sim):
    return sim["apex_first_time"] is not None and sim["n_apex_pts"] > 0


def find_chi_crit(beta, sigma):
    last_with_apex = None
    for chi in CHI_RANGE:
        params = dict(BASE)
        params["beta"] = beta
        params["sigma"] = sigma
        params["chi_out"] = chi
        sim = run_sim(params, outdir=f"runs_boundary_b{beta:.3f}_s{sigma:.3f}_c{chi:.3f}")
        if apex_exists(sim):
            last_with_apex = chi
        else:
            if last_with_apex is not None:
                return last_with_apex
            else:
                return CHI_RANGE[0]
    return last_with_apex


def main():
    boundary = []
    for beta in BETA_RANGE:
        for sigma in SIGMA_RANGE:
            chi_crit = find_chi_crit(beta, sigma)
            boundary.append({
                "beta": float(beta),
                "sigma": float(sigma),
                "chi_crit": float(chi_crit) if chi_crit is not None else None,
            })
    print(json.dumps({"Boundary": boundary}, indent=2))


if __name__ == "__main__":
    main()

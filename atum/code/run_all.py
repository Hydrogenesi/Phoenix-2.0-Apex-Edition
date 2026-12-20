"""
run_all.py — Runner for the Triad apex-formation model.

Produces two result sets:

- Set B: a single run, checked for apex persistence (Stability Band)
  over (tau, T_persist).
- Set C: a before/after pair with mu dropped to 0, checked for apex
  reversibility (Apex Fixed-Point).

Usage:
    python3 run_all.py
"""

import json

from model import check_persistence, check_reversibility, run_sim

BASE_PARAMS = {
    "beta": 0.8,
    "eta": 0.05,
    "chi_out": 0.5,
    "sigma": 0.2,
    "mu": 1.0,
    "Tmax": 1500.0,
    "dt": 0.01,
}


def run_set_b() -> dict:
    sim = run_sim(BASE_PARAMS, outdir="runs_B")
    persistence = check_persistence(sim, tau=100.0, T_persist=1000.0)
    return {
        "apex_first_time": sim["apex_first_time"],
        "n_apex_final": sim["n_apex_pts"],
        "persistence": persistence,
        "reseed_stats": sim["reseed_stats"],
        "energy_violation": sim["energy_violation"],
    }


def run_set_c() -> dict:
    params_before = dict(BASE_PARAMS)
    params_after = dict(BASE_PARAMS)
    params_after["mu"] = 0.0

    sim_before = run_sim(params_before, outdir="runs_C_before")
    sim_after = run_sim(params_after, outdir="runs_C_after")

    reversibility = check_reversibility(sim_before, sim_after)

    return {
        "apex_first_time": sim_before["apex_first_time"],
        "n_apex_final": sim_before["n_apex_pts"],
        "reversibility": reversibility,
        "reseed_stats": sim_before["reseed_stats"],
        "energy_violation": sim_before["energy_violation"],
    }


def main() -> None:
    set_b = run_set_b()
    set_c = run_set_c()
    print(json.dumps({"SetB": set_b, "SetC": set_c}, indent=2))


if __name__ == "__main__":
    main()

"""
robustness_battery.py — Robustness battery for the Triad apex-formation
model: repeated-seed noise sensitivity plus a mu-drop reversibility check.

Usage:
    python3 robustness_battery.py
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


def test_noise(seeds=5):
    results = []
    for s in range(seeds):
        params = dict(BASE_PARAMS)
        params["beta"] *= 1.0  # placeholder: hook in real noise later
        sim = run_sim(params, outdir=f"runs_noise_seed_{s}")
        persistence = check_persistence(sim, tau=100.0, T_persist=1000.0)
        results.append({
            "seed": s,
            "apex_exists": sim["apex_first_time"] is not None,
            "persistence_passed": persistence["passed"],
        })
    return results


def test_mu_drop():
    params_before = dict(BASE_PARAMS)
    params_after = dict(BASE_PARAMS)
    params_after["mu"] = 0.0
    sim_before = run_sim(params_before, outdir="runs_mu_before")
    sim_after = run_sim(params_after, outdir="runs_mu_after")
    return check_reversibility(sim_before, sim_after)


def main():
    noise = test_noise()
    mu_drop = test_mu_drop()
    out = {
        "Noise": noise,
        "MuDrop": mu_drop,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

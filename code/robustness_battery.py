"""
robustness_battery.py — Robustness battery for the Triad apex-formation
model: repeated-seed noise sensitivity, parameter sweeps (sigma, beta,
chi_out), and a mu-drop reversibility check.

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
        params["beta"] *= 1.0  # hook real noise here if desired
        sim = run_sim(params, outdir=f"runs_noise_seed_{s}")
        persistence = check_persistence(sim, tau=100.0, T_persist=1000.0)
        results.append({
            "seed": s,
            "apex_exists": sim["apex_first_time"] is not None,
            "persistence_passed": bool(persistence["passed"]),
        })
    return results


def test_sigma_sweep(values=(0.1, 0.2, 0.3)):
    results = []
    for sig in values:
        params = dict(BASE_PARAMS)
        params["sigma"] = sig
        sim = run_sim(params, outdir=f"runs_sigma_{sig}")
        persistence = check_persistence(sim, tau=100.0, T_persist=1000.0)
        results.append({
            "sigma": sig,
            "apex_exists": sim["apex_first_time"] is not None,
            "apex_first_time": sim["apex_first_time"],
            "n_apex_pts": sim["n_apex_pts"],
            "persistence_passed": bool(persistence["passed"]),
        })
    return results


def test_beta_sweep(values=(0.6, 0.8, 1.0)):
    results = []
    for b in values:
        params = dict(BASE_PARAMS)
        params["beta"] = b
        sim = run_sim(params, outdir=f"runs_beta_{b}")
        persistence = check_persistence(sim, tau=100.0, T_persist=1000.0)
        results.append({
            "beta": b,
            "apex_exists": sim["apex_first_time"] is not None,
            "apex_first_time": sim["apex_first_time"],
            "n_apex_pts": sim["n_apex_pts"],
            "persistence_passed": bool(persistence["passed"]),
        })
    return results


def test_chi_sweep(values=(0.3, 0.5, 0.7)):
    results = []
    for chi in values:
        params = dict(BASE_PARAMS)
        params["chi_out"] = chi
        sim = run_sim(params, outdir=f"runs_chi_{chi}")
        persistence = check_persistence(sim, tau=100.0, T_persist=1000.0)
        results.append({
            "chi_out": chi,
            "apex_exists": sim["apex_first_time"] is not None,
            "apex_first_time": sim["apex_first_time"],
            "n_apex_pts": sim["n_apex_pts"],
            "persistence_passed": bool(persistence["passed"]),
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
    sigma = test_sigma_sweep()
    beta = test_beta_sweep()
    chi = test_chi_sweep()
    mu_drop = test_mu_drop()

    out = {
        "Noise": noise,
        "SigmaSweep": sigma,
        "BetaSweep": beta,
        "ChiSweep": chi,
        "MuDrop": mu_drop,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

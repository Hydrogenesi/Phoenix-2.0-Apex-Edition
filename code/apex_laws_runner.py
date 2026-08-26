"""
apex_laws_runner.py — Runner exercising all four Apex Laws against the
Triad apex-formation model (model.py):

- Apex: does an apex form at all?
- ApexFixedPoint: does the apex stay formed after mu is dropped to 0
  (reversibility check)?
- ConvergenceEnvelope: does the apex persist over (tau, T_persist)?
- StabilityBand: does the apex still form and persist under jittered
  beta/sigma across several seeds?

Usage:
    python3 apex_laws_runner.py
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


def run_apex(params):
    sim = run_sim(params, outdir="runs_apex")
    apex_exists = sim["apex_first_time"] is not None and sim["n_apex_pts"] > 0
    return {
        "apex_exists": bool(apex_exists),
        "apex_first_time": sim["apex_first_time"],
        "n_apex_pts": sim["n_apex_pts"],
    }


def run_fixed_point(params):
    params_before = dict(params)
    params_after = dict(params)
    params_after["mu"] = 0.0

    sim_before = run_sim(params_before, outdir="runs_fixed_before")
    sim_after = run_sim(params_after, outdir="runs_fixed_after")

    return check_reversibility(sim_before, sim_after)


def run_convergence_envelope(params, tau=100.0, T_persist=1000.0):
    sim = run_sim(params, outdir="runs_convergence")
    return check_persistence(sim, tau=tau, T_persist=T_persist)


def run_stability_band(params, jitter_frac=0.15, seeds=5):
    results = []
    for i in range(seeds):
        jittered = dict(params)
        # simple symmetric jitter on sigma and beta
        sign = -1 if i % 2 == 0 else 1
        jittered["sigma"] = params["sigma"] * (1.0 + sign * jitter_frac)
        jittered["beta"] = params["beta"] * (1.0 + sign * jitter_frac)

        sim = run_sim(jittered, outdir=f"runs_stability_seed_{i}")
        apex_exists = sim["apex_first_time"] is not None and sim["n_apex_pts"] > 0
        persistence = check_persistence(sim, tau=100.0, T_persist=1000.0)

        results.append({
            "seed": i,
            "params": {
                "beta": jittered["beta"],
                "sigma": jittered["sigma"],
            },
            "apex_exists": bool(apex_exists),
            "apex_first_time": sim["apex_first_time"],
            "n_apex_pts": sim["n_apex_pts"],
            "persistence_passed": bool(persistence["passed"]),
        })

    band_ok = all(r["apex_exists"] and r["persistence_passed"] for r in results)
    return {
        "band_ok": bool(band_ok),
        "samples": results,
    }


def main():
    apex = run_apex(BASE_PARAMS)
    fixed_point = run_fixed_point(BASE_PARAMS)
    convergence = run_convergence_envelope(BASE_PARAMS)
    stability = run_stability_band(BASE_PARAMS)

    out = {
        "Apex": apex,
        "ApexFixedPoint": fixed_point,
        "ConvergenceEnvelope": convergence,
        "StabilityBand": stability,
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()

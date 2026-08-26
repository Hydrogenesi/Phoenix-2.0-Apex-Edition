"""
critical_point_detection.py — Bisection search for the critical value of
a model parameter at which apex formation turns on/off.

The phase diagram (phase_diagram.py) showed that, at the base chi_out,
apex existence is flat across the whole (beta, sigma) grid: those
parameters only shift *when* the apex forms, not *whether* it does,
because saturation = 14*(1 - 0.5*chi_out) does not depend on them and
Tmax is far larger than the growth time constant. The real transition
is in chi_out, where saturation crosses the apex_threshold (10.0) at
chi_out = 2*(1 - 10/14) ≈ 0.5714.

This module finds that boundary numerically (by bisection on run_sim's
actual apex_exists outcome, not the closed-form saturation formula) so
it stays correct if the model's dynamics change, and reports "no
transition in range" honestly for parameters (like beta, sigma) whose
sweep range doesn't cross a boundary.

Usage:
    python3 critical_point_detection.py
"""

import json

from model import run_sim

BASE_PARAMS = {
    "beta": 0.8,
    "eta": 0.05,
    "chi_out": 0.5,
    "sigma": 0.2,
    "mu": 1.0,
    "Tmax": 1500.0,
    "dt": 0.01,
}


def _apex_exists(params: dict) -> bool:
    sim = run_sim(params, outdir="runs_critical_point")
    return sim["apex_first_time"] is not None and sim["n_apex_pts"] > 0


def find_critical_point(
    param_name: str,
    lo: float,
    hi: float,
    base_params: dict = BASE_PARAMS,
    tol: float = 1e-3,
    max_iter: int = 50,
) -> dict:
    """
    Bisect param_name over [lo, hi] for the boundary where apex_exists
    flips. Assumes at most one transition in the bracket; if apex_exists
    is the same at both ends, reports that no transition was found
    rather than guessing.
    """
    params_lo = dict(base_params)
    params_lo[param_name] = lo
    params_hi = dict(base_params)
    params_hi[param_name] = hi

    exists_lo = _apex_exists(params_lo)
    exists_hi = _apex_exists(params_hi)

    if exists_lo == exists_hi:
        return {
            "param": param_name,
            "bracket": [lo, hi],
            "critical_value": None,
            "apex_exists_at_lo": exists_lo,
            "apex_exists_at_hi": exists_hi,
            "note": (
                f"No transition found in [{lo}, {hi}]: apex_exists is "
                f"{exists_lo} at both ends."
            ),
        }

    a, b = lo, hi
    exists_a = exists_lo
    iterations = 0
    while (b - a) > tol and iterations < max_iter:
        mid = 0.5 * (a + b)
        params_mid = dict(base_params)
        params_mid[param_name] = mid
        exists_mid = _apex_exists(params_mid)
        if exists_mid == exists_a:
            a = mid
        else:
            b = mid
        iterations += 1

    critical_value = 0.5 * (a + b)
    return {
        "param": param_name,
        "bracket": [lo, hi],
        "critical_value": critical_value,
        "apex_exists_below": exists_lo,
        "apex_exists_above": exists_hi,
        "iterations": iterations,
        "tol": tol,
        "note": (
            f"apex_exists flips from {exists_lo} to {exists_hi} at "
            f"{param_name} ~= {critical_value:.6f}"
        ),
    }


def run_all_critical_points() -> dict:
    return {
        "chi_out": find_critical_point("chi_out", 0.3, 0.9),
        "beta": find_critical_point("beta", 0.1, 2.0),
        "sigma": find_critical_point("sigma", 0.01, 1.0),
    }


def main() -> None:
    print(json.dumps(run_all_critical_points(), indent=2))


if __name__ == "__main__":
    main()

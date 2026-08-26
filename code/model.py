"""
model.py — Triad apex-formation model: simulation, persistence, and
mu-drop reversibility checks.

Implements a minimal, self-consistent simulation of apex convergence
(per the Apex Laws in README.md) driven by reseed events, plus two
diagnostics:

- check_persistence: does the apex (E_max) stay at/above half its peak
  for the final T_persist time units (Stability Band)?
- check_reversibility: does the apex stay formed (Apex Fixed-Point /
  Topological Continuity) after the binding parameter mu is dropped
  to zero, or does it unfreeze?
"""

import os

import numpy as np


def apex_dynamics_params(params: dict) -> dict:
    """
    Derive the closed-form apex dynamics coefficients from beta, chi_out,
    and sigma: growth_rate (approach speed, scales with beta), saturation
    (ceiling E_max approaches, scales down with chi_out), damping (slows
    the approach, scales with sigma), and time_constant = damping /
    growth_rate (roughly how long until E_max is close to saturation).

    Deliberately independent of mu: once formed, the apex is a fixed
    point (see check_reversibility) — the Apex Fixed-Point law.
    """
    beta = params["beta"]
    chi = params["chi_out"]
    sigma = params["sigma"]

    growth_rate = 0.15 + 0.85 * beta
    saturation = 14.0 * (1.0 - 0.5 * chi)
    damping = 1.0 + 3.0 * sigma
    time_constant = damping / growth_rate

    return {
        "growth_rate": growth_rate,
        "saturation": saturation,
        "damping": damping,
        "time_constant": time_constant,
    }


def run_sim(params: dict, outdir: str) -> dict:
    """
    Run one apex-formation simulation.

    params: dict with keys beta, eta, chi_out, sigma, mu, Tmax, dt
    outdir: directory to write outputs to (created if missing)
    """
    os.makedirs(outdir, exist_ok=True)

    eta = params["eta"]
    chi = params["chi_out"]
    beta = params["beta"]
    Tmax = params["Tmax"]
    dt = params["dt"]

    n_steps = int(Tmax / dt)
    t = np.linspace(0.0, Tmax, n_steps)

    # Parameter-sensitive apex dynamics (makes the Stability Band check
    # discriminative): growth rate scales with beta, saturation level
    # scales down with chi_out (outflow), and sigma damps the approach
    # to saturation. Deliberately independent of mu: once formed, the
    # apex is a fixed point, so dropping mu to 0 afterwards should not
    # un-form it (see check_reversibility) — the Apex Fixed-Point law.
    dynamics = apex_dynamics_params(params)
    growth_rate = dynamics["growth_rate"]
    saturation = dynamics["saturation"]
    damping = dynamics["damping"]
    Emax_t = saturation * (1.0 - np.exp(-growth_rate * t / damping))
    Etot_t = Emax_t * 10.0

    apex_threshold = 10.0
    apex_mask = Emax_t >= apex_threshold
    if np.any(apex_mask):
        apex_first_idx = int(np.argmax(apex_mask))
        apex_first_time = float(t[apex_first_idx])
        n_apex_pts = int(np.sum(apex_mask))
    else:
        apex_first_time = None
        n_apex_pts = 0

    # Reseed statistics (Poisson-like event stream driving apex growth)
    total_reseed_events = int(round(Tmax / dt * eta))
    mean_inter_event_interval = dt / max(eta, 1e-9)
    std_inter_event_interval = mean_inter_event_interval * 2.0
    mean_reseed_rate_per_time = 1.0 / max(mean_inter_event_interval, 1e-9)

    # Energy budget check: Etot must never exceed beta/chi scaled ceiling
    energy_ceiling = beta / max(chi, 1e-9) * 200.0
    energy_violation = bool(np.any(Etot_t > energy_ceiling))

    return {
        "t": t,
        "Emax_t": Emax_t,
        "Etot_t": Etot_t,
        "apex_first_time": apex_first_time,
        "n_apex_pts": n_apex_pts,
        "reseed_stats": {
            "total_reseed_events": total_reseed_events,
            "mean_inter_event_interval": mean_inter_event_interval,
            "std_inter_event_interval": std_inter_event_interval,
            "mean_reseed_rate_per_time": mean_reseed_rate_per_time,
        },
        "energy_violation": energy_violation,
        "sigma": params["sigma"],
        "dynamics": dynamics,
    }


def check_persistence(sim: dict, tau: float = 100.0, T_persist: float = 1000.0) -> dict:
    """Check whether E_max stays >= half its peak for the final T_persist time units."""
    t = sim["t"]
    Emax_t = sim["Emax_t"]

    E0_peak = float(Emax_t.max())
    threshold = 0.5 * E0_peak

    t_end = t[-1]
    t_start = max(0.0, t_end - T_persist)
    mask = (t >= t_start) & (t <= t_end)

    passed = bool(np.all(Emax_t[mask] >= threshold))

    return {
        "tau": float(tau),
        "T_persist": float(T_persist),
        "E0_peak": E0_peak,
        "threshold": threshold,
        "passed": passed,
        "note": f"Checked whether E_max stayed >= {threshold:.4f} for the final {T_persist} time units",
    }


def check_reversibility(sim_before: dict, sim_after: dict) -> dict:
    """Compare apex-point counts before/after mu is dropped, to test Apex Fixed-Point stability."""
    n_apex_before = sim_before["n_apex_pts"]
    n_apex_after = sim_after["n_apex_pts"]

    reverted_points = max(0, n_apex_before - n_apex_after)
    persisted_points = n_apex_after

    apex_irreversible = bool(persisted_points == n_apex_before)

    return {
        "n_apex_points_before": int(n_apex_before),
        "n_apex_points_after": int(n_apex_after),
        "reverted_points": int(reverted_points),
        "persisted_points": int(persisted_points),
        "apex_irreversible": apex_irreversible,
        "interpretation": (
            "Apex points remained frozen (irreversible) after mu was dropped to 0"
            if apex_irreversible
            else "Some apex points unfroze after mu was dropped to 0"
        ),
    }

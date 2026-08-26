"""
apex_report.py — JSON Apex Laws diagnostic: all four law checks plus
the robustness battery (noise, beta/sigma/chi_out sweeps, mu-drop) in
one combined report.

Usage:
    python3 apex_report.py
"""

import json

from apex_laws_runner import (
    BASE_PARAMS,
    run_apex,
    run_convergence_envelope,
    run_fixed_point,
    run_stability_band,
)
from robustness_battery import (
    test_beta_sweep,
    test_chi_sweep,
    test_mu_drop,
    test_noise,
    test_sigma_sweep,
)


def main():
    apex = run_apex(BASE_PARAMS)
    fixed_point = run_fixed_point(BASE_PARAMS)
    convergence = run_convergence_envelope(BASE_PARAMS)
    stability = run_stability_band(BASE_PARAMS)

    noise = test_noise()
    sigma = test_sigma_sweep()
    beta = test_beta_sweep()
    chi = test_chi_sweep()
    mu_drop = test_mu_drop()

    report = {
        "Apex": apex,
        "ApexFixedPoint": fixed_point,
        "ConvergenceEnvelope": convergence,
        "StabilityBand": stability,
        "RobustnessBattery": {
            "Noise": noise,
            "SigmaSweep": sigma,
            "BetaSweep": beta,
            "ChiSweep": chi,
            "MuDrop": mu_drop,
        },
    }

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

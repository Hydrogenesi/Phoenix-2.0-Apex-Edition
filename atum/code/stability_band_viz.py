"""
stability_band_viz.py — Plot apex_first_time vs beta for the Stability
Band samples produced by apex_laws_runner.run_stability_band.

Usage:
    python3 stability_band_viz.py [outfile.png]

Saves a PNG (default: stability_band.png) since this may run headless.
"""

import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from apex_laws_runner import BASE_PARAMS, run_stability_band

if __name__ == "__main__":
    outfile = sys.argv[1] if len(sys.argv) > 1 else "stability_band.png"

    band = run_stability_band(BASE_PARAMS)
    samples = band["samples"]

    betas = [s["params"]["beta"] for s in samples]
    apex_times = [s["apex_first_time"] for s in samples]

    plt.scatter(betas, apex_times, c="blue", label="apex_first_time vs beta")
    plt.xlabel("beta")
    plt.ylabel("apex_first_time")
    plt.title("Stability Band: apex_first_time vs beta (sigma jittered)")
    plt.grid(True)
    plt.legend()
    plt.savefig(outfile)
    print(f"Saved {outfile}")

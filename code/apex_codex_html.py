# code/apex_codex_html.py

import json
import base64
from io import BytesIO
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from apex_codex_figure import _robustness_pass_summary
from apex_laws_runner import BASE_PARAMS
from triad_config import ATLAS_DIR

# Closed-form apex threshold crossing: 14*(1-0.5*chi)=10 => chi=2*(1-10/14)
CHI_CRIT_DEFAULT = 2.0 * (1.0 - 10.0 / 14.0)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def png_to_data_uri(path):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def fig_to_data_uri(fig):
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=120)
    plt.close(fig)
    buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def make_saturation_curve(params, chi_crit):
    chi = np.linspace(0.0, 1.0, 200)
    # True saturation law: 14 * (1 - 0.5 * chi_out) — does not depend on
    # params (beta/sigma/mu only affect timing, never the ceiling); params
    # is kept for signature symmetry with the other panel functions.
    sat = 14.0 * (1.0 - 0.5 * chi)
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.plot(chi, sat, color="purple", label="saturation(chi_out)")
    ax.axhline(10.0, color="gray", linestyle="--", linewidth=1, label="apex threshold")
    ax.axvline(chi_crit, color="red", linestyle="--", linewidth=1, label=f"chi_crit≈{chi_crit:.3f}")
    ax.set_xlabel("chi_out")
    ax.set_ylabel("saturation")
    ax.set_title("Saturation Curve")
    ax.legend(fontsize=8)
    return fig_to_data_uri(fig)


def make_apex_first_time_plot(apex_json):
    aft = apex_json["Apex"]["apex_first_time"]
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.bar(["baseline"], [aft], color="steelblue")
    ax.set_ylabel("time")
    ax.set_title("Apex First-Time")
    return fig_to_data_uri(fig)


def make_collapse_gap_plot(boundary_json):
    chi_last = [d["chi_last_apex"] for d in boundary_json["FullBoundarySurface"]]
    chi_collapse = [d["chi_collapse"] for d in boundary_json["FullBoundarySurface"]]
    gap = np.array(chi_collapse) - np.array(chi_last)
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.hist(gap, bins=20, color="darkred")
    ax.set_xlabel("gap (chi_collapse - chi_last_apex)")
    ax.set_ylabel("count")
    ax.set_title("n_apex_pts Collapse Gap")
    return fig_to_data_uri(fig)


def make_robustness_summary_plot(robustness_json):
    # Noise/SigmaSweep/BetaSweep/ChiSweep are lists of per-sample dicts and
    # MuDrop is a single dict with different keys — _robustness_pass_summary
    # (already verified in apex_codex_figure.py) handles that shape
    # correctly, including chi_out=0.7's apex_exists=False being expected
    # boundary behavior rather than a failure.
    summary = _robustness_pass_summary(robustness_json)
    tests = list(summary.keys())
    vals = [1 if summary[t] else 0 for t in tests]
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.bar(tests, vals, color="green")
    ax.set_ylabel("pass=1 fail=0")
    ax.set_xticks(range(len(tests)))
    ax.set_xticklabels(tests, rotation=45, ha="right", fontsize=8)
    ax.set_title("Robustness Summary")
    return fig_to_data_uri(fig)


def build_html(phase_uri, boundary_uri, stability_uri,
               sat_uri, aft_uri, gap_uri, robust_uri,
               commit_hash, timestamp):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Apex Codex — Multi-Panel Visual Summary</title>
<style>
body {{
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  margin: 20px;
  background: #111;
  color: #eee;
}}
h1 {{
  text-align: center;
  margin-bottom: 10px;
}}
.codex-grid {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  grid-gap: 20px;
}}
.panel {{
  background: #1b1b1b;
  border-radius: 8px;
  padding: 10px;
  box-shadow: 0 0 8px rgba(0,0,0,0.6);
}}
.panel h2 {{
  font-size: 16px;
  margin: 0 0 8px 0;
}}
.panel img {{
  max-width: 100%;
  border-radius: 4px;
}}
.caption {{
  font-size: 12px;
  margin-top: 6px;
  color: #ccc;
}}
.provenance {{
  margin-top: 20px;
  font-size: 12px;
  color: #aaa;
}}
</style>
</head>
<body>
<h1>Apex Codex — Multi-Panel Visual Summary</h1>

<div class="codex-grid">
  <div class="panel">
    <h2>Phase Diagram</h2>
    <img src="{phase_uri}" alt="Phase Diagram">
    <div class="caption">Phase structure of apex existence across baseline parameter space.</div>
  </div>
  <div class="panel">
    <h2>Boundary Surface</h2>
    <img src="{boundary_uri}" alt="Boundary Surface">
    <div class="caption">χ_out boundary surface across β and σ, showing apex existence region.</div>
  </div>
  <div class="panel">
    <h2>Stability Band</h2>
    <img src="{stability_uri}" alt="Stability Band">
    <div class="caption">Stability envelope width for apex persistence under perturbations.</div>
  </div>

  <div class="panel">
    <h2>Saturation Curve</h2>
    <img src="{sat_uri}" alt="Saturation Curve">
    <div class="caption">True saturation(χ_out) law with apex threshold and χ_crit crossing marked.</div>
  </div>
  <div class="panel">
    <h2>Apex First-Time</h2>
    <img src="{aft_uri}" alt="Apex First-Time">
    <div class="caption">Time to first apex under baseline parameters.</div>
  </div>
  <div class="panel">
    <h2>Collapse Gap</h2>
    <img src="{gap_uri}" alt="Collapse Gap">
    <div class="caption">Distribution of χ_collapse − χ_last_apex across the full boundary surface.</div>
  </div>

  <div class="panel">
    <h2>Robustness Summary</h2>
    <img src="{robust_uri}" alt="Robustness Summary">
    <div class="caption">Pass/fail summary across robustness battery scenarios.</div>
  </div>
  <div class="panel"></div>
  <div class="panel"></div>
</div>

<div class="provenance">
  <div><strong>Commit Hash:</strong> {commit_hash}</div>
  <div><strong>Generated:</strong> {timestamp}</div>
  <div><strong>Atlas Runner:</strong> apex_atlas.py</div>
  <div><strong>Codex HTML Generator:</strong> apex_codex_html.py</div>
</div>

</body>
</html>
"""


def main():
    apex_json = load_json(f"{ATLAS_DIR}/apex_laws.json")
    boundary_json = load_json(f"{ATLAS_DIR}/full_boundary_surface.json")
    robustness_json = load_json(f"{ATLAS_DIR}/robustness_battery.json")

    chi_crit = CHI_CRIT_DEFAULT

    phase_uri = png_to_data_uri("phase_diagram.png")
    boundary_uri = png_to_data_uri("boundary_surface.png")
    stability_uri = png_to_data_uri("stability_band.png")

    sat_uri = make_saturation_curve(BASE_PARAMS, chi_crit)
    aft_uri = make_apex_first_time_plot(apex_json)
    gap_uri = make_collapse_gap_plot(boundary_json)
    robust_uri = make_robustness_summary_plot(robustness_json)

    # Commit hash and timestamp (best-effort; if git not available, leave blank)
    try:
        import subprocess
        commit_hash = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], encoding="utf-8"
        ).strip()
    except Exception:
        commit_hash = "unknown"

    timestamp = datetime.now().isoformat(timespec="seconds")

    html = build_html(
        phase_uri, boundary_uri, stability_uri,
        sat_uri, aft_uri, gap_uri, robust_uri,
        commit_hash, timestamp
    )

    out_path = f"{ATLAS_DIR}/apex_codex.html"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()

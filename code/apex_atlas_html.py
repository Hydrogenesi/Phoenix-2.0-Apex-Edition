"""
apex_atlas_html.py — Self-contained HTML export of the Apex Atlas: the
same law/critical-point/boundary tables as apex_law_report.py, plus the
three Atlas PNGs embedded as base64 data URIs (no external file
dependencies — the page works standalone).

Usage:
    python3 apex_atlas_html.py [outfile.html]

Expects phase_diagram.png, stability_band.png, and boundary_surface.png
to already exist in the current directory (apex_atlas.py generates
them before running this step). Missing images are noted in the page
rather than failing the build.

Writes an HTML file (default: apex_atlas.html).
"""

import base64
import os
import sys
from datetime import datetime, timezone
from html import escape

from apex_law_report import check_boundary_flatness
from apex_laws_runner import (
    BASE_PARAMS,
    run_apex,
    run_convergence_envelope,
    run_fixed_point,
    run_stability_band,
)
from critical_point_detection import run_all_critical_points

IMAGES = [
    ("Phase Diagram (beta vs sigma)", "phase_diagram.png"),
    ("Stability Band (apex_first_time vs beta)", "stability_band.png"),
    ("Boundary Surface (chi_out critical over beta, sigma)", "boundary_surface.png"),
]


def _status(passed: bool) -> str:
    return "PASS" if passed else "FAIL"


def _status_class(passed: bool) -> str:
    return "pass" if passed else "fail"


def _img_data_uri(path: str) -> str | None:
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def build_html() -> str:
    apex = run_apex(BASE_PARAMS)
    fixed_point = run_fixed_point(BASE_PARAMS)
    convergence = run_convergence_envelope(BASE_PARAMS)
    stability = run_stability_band(BASE_PARAMS)
    critical_points = run_all_critical_points()
    boundary = check_boundary_flatness()

    apex_pass = apex["apex_exists"]
    fixed_point_pass = fixed_point["apex_irreversible"]
    convergence_pass = convergence["passed"]
    stability_pass = stability["band_ok"]
    all_pass = apex_pass and fixed_point_pass and convergence_pass and stability_pass

    rows_summary = [
        ("Apex", apex_pass, f"first formed at t={apex['apex_first_time']}, {apex['n_apex_pts']} apex points"),
        ("Apex Fixed-Point", fixed_point_pass, fixed_point["interpretation"]),
        (
            "Convergence Envelope",
            convergence_pass,
            f"E_max stayed &gt;= {convergence['threshold']:.4f} for final {convergence['T_persist']} time units",
        ),
        (
            "Stability Band",
            stability_pass,
            f"{len(stability['samples'])} jittered seeds, all "
            f"{'consistent' if stability_pass else 'NOT all consistent'}",
        ),
    ]

    critical_rows = ""
    for param, result in critical_points.items():
        cv = result["critical_value"]
        cv_str = f"{cv:.6f}" if cv is not None else "none found"
        critical_rows += (
            f"<tr><td>{escape(param)}</td><td>{escape(str(result['bracket']))}</td>"
            f"<td>{cv_str}</td><td>{escape(result['note'])}</td></tr>\n"
        )

    boundary_rows = ""
    for s in boundary["samples"]:
        cv = f"{s['chi_crit']:.6f}" if s["chi_crit"] is not None else "none"
        boundary_rows += f"<tr><td>{s['beta']}</td><td>{s['sigma']}</td><td>{cv}</td></tr>\n"

    stability_rows = ""
    for s in stability["samples"]:
        stability_rows += (
            f"<tr><td>{s['seed']}</td><td>{s['params']['beta']:.4f}</td>"
            f"<td>{s['params']['sigma']:.4f}</td><td>{s['apex_exists']}</td>"
            f"<td>{s['apex_first_time']}</td><td>{s['n_apex_pts']}</td>"
            f"<td>{s['persistence_passed']}</td></tr>\n"
        )

    summary_rows = "".join(
        f"<tr><td>{escape(name)}</td>"
        f"<td class='{_status_class(passed)}'>{_status(passed)}</td>"
        f"<td>{detail}</td></tr>\n"
        for name, passed, detail in rows_summary
    )

    image_sections = ""
    for title, filename in IMAGES:
        uri = _img_data_uri(filename)
        if uri:
            image_sections += (
                f"<figure><figcaption>{escape(title)}</figcaption>"
                f"<img src='{uri}' alt='{escape(title)}'></figure>\n"
            )
        else:
            image_sections += (
                f"<figure><figcaption>{escape(title)}</figcaption>"
                f"<p class='missing'>{escape(filename)} not found — run apex_atlas.py first.</p></figure>\n"
            )

    boundary_note = (
        f"chi_out critical value at 5 representative (beta, sigma) points: "
        f"spread = {boundary['spread']:.6f}. {boundary['note']}"
        if boundary["spread"] is not None
        else "No critical chi_out found at the sampled points."
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Apex Atlas Report</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Helvetica, Arial, sans-serif;
          max-width: 960px; margin: 2rem auto; padding: 0 1rem; color: #1a1a1a; }}
  h1, h2 {{ border-bottom: 1px solid #ddd; padding-bottom: 0.3rem; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
  th, td {{ border: 1px solid #ccc; padding: 0.4rem 0.6rem; text-align: left; font-size: 0.9rem; }}
  th {{ background: #f4f4f4; }}
  td.pass {{ color: #0a7d2c; font-weight: bold; }}
  td.fail {{ color: #b00020; font-weight: bold; }}
  .overall {{ font-size: 1.2rem; font-weight: bold; }}
  figure {{ margin: 1.5rem 0; }}
  figure img {{ max-width: 100%; border: 1px solid #ddd; }}
  figcaption {{ font-weight: bold; margin-bottom: 0.5rem; }}
  .missing {{ color: #b00020; }}
  code {{ background: #f4f4f4; padding: 0.1rem 0.3rem; }}
</style>
</head>
<body>
<h1>Apex Atlas Report</h1>
<p>Generated: {escape(datetime.now(timezone.utc).isoformat())}</p>
<p class="overall {_status_class(all_pass)}">Overall: {_status(all_pass)}</p>
<p>Base parameters: <code>{escape(str(BASE_PARAMS))}</code></p>

<h2>Summary</h2>
<table>
<tr><th>Law</th><th>Status</th><th>Detail</th></tr>
{summary_rows}
</table>

<h2>Critical Points</h2>
<p>Bisection search for where apex formation turns on/off, per parameter:</p>
<table>
<tr><th>Parameter</th><th>Bracket</th><th>Critical Value</th><th>Note</th></tr>
{critical_rows}
</table>

<h2>Boundary Surface (spot-check)</h2>
<p>{escape(boundary_note)}</p>
<table>
<tr><th>beta</th><th>sigma</th><th>chi_crit</th></tr>
{boundary_rows}
</table>

<h2>Stability Band Samples</h2>
<table>
<tr><th>Seed</th><th>beta</th><th>sigma</th><th>apex_exists</th><th>apex_first_time</th><th>n_apex_pts</th><th>persistence_passed</th></tr>
{stability_rows}
</table>

<h2>Diagrams</h2>
{image_sections}
</body>
</html>
"""


def main() -> None:
    outfile = sys.argv[1] if len(sys.argv) > 1 else "apex_atlas.html"
    html = build_html()
    with open(outfile, "w") as f:
        f.write(html)
    print(f"Saved {outfile}")


if __name__ == "__main__":
    main()

"""
apex_law_report.py — Auto-generated Markdown report on the Triad Apex
Laws: runs apex_laws_runner's four law checks, critical_point_detection's
boundary search, and a fast boundary-flatness spot-check, then writes a
human-readable summary.

Usage:
    python3 apex_law_report.py [outfile.md]

Writes a Markdown report (default: apex_law_report.md).
"""

import sys
from datetime import datetime, timezone

from apex_laws_runner import (
    BASE_PARAMS,
    run_apex,
    run_convergence_envelope,
    run_fixed_point,
    run_stability_band,
)
from critical_point_detection import find_critical_point, run_all_critical_points

# Corners + center of the (beta, sigma) grid used by phase_diagram.py /
# full_boundary_surface.py. Bisecting chi_out at just these 5 points
# (~50 sims total) is enough to confirm whether the boundary is flat,
# without paying for the full 144-point / 8640-sim sweep on every report.
BOUNDARY_SPOT_CHECK_POINTS = [
    (0.4, 0.05),
    (0.4, 0.35),
    (1.2, 0.05),
    (1.2, 0.35),
    (0.8, 0.20),
]


def check_boundary_flatness(chi_bracket=(0.3, 0.9), tol=1e-3):
    """Bisect chi_out at 5 representative (beta, sigma) points and report
    whether the critical chi_out is the same everywhere (flat boundary)."""
    samples = []
    for beta, sigma in BOUNDARY_SPOT_CHECK_POINTS:
        params = dict(BASE_PARAMS)
        params["beta"] = beta
        params["sigma"] = sigma
        result = find_critical_point(
            "chi_out", chi_bracket[0], chi_bracket[1], base_params=params, tol=tol
        )
        samples.append({
            "beta": beta,
            "sigma": sigma,
            "chi_crit": result["critical_value"],
        })

    values = [s["chi_crit"] for s in samples if s["chi_crit"] is not None]
    if not values:
        flat = None
        spread = None
    else:
        spread = max(values) - min(values)
        flat = spread <= 2 * tol

    return {
        "samples": samples,
        "spread": spread,
        "flat": flat,
        "note": (
            "Boundary is flat across beta/sigma (matches phase_diagram.py "
            "and full_boundary_surface.py findings)"
            if flat
            else "Boundary VARIES across beta/sigma — re-check full_boundary_surface.py"
        ),
    }


def _status(passed: bool) -> str:
    return "PASS" if passed else "FAIL"


def build_report() -> str:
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

    lines = []
    lines.append("# Apex Law Report")
    lines.append("")
    lines.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    lines.append("")
    lines.append(f"**Overall: {_status(all_pass)}**")
    lines.append("")
    lines.append("Base parameters:")
    lines.append("")
    lines.append("```json")
    lines.append(str(BASE_PARAMS))
    lines.append("```")
    lines.append("")

    lines.append("## Summary")
    lines.append("")
    lines.append("| Law | Status | Detail |")
    lines.append("|---|---|---|")
    lines.append(
        f"| Apex | {_status(apex_pass)} | "
        f"first formed at t={apex['apex_first_time']}, "
        f"{apex['n_apex_pts']} apex points |"
    )
    lines.append(
        f"| Apex Fixed-Point | {_status(fixed_point_pass)} | {fixed_point['interpretation']} |"
    )
    lines.append(
        f"| Convergence Envelope | {_status(convergence_pass)} | "
        f"E_max stayed >= {convergence['threshold']:.4f} for final "
        f"{convergence['T_persist']} time units |"
    )
    lines.append(
        f"| Stability Band | {_status(stability_pass)} | "
        f"{len(stability['samples'])} jittered seeds, all "
        f"{'consistent' if stability_pass else 'NOT all consistent'} |"
    )
    lines.append("")

    lines.append("## Critical Points")
    lines.append("")
    lines.append("Bisection search for where apex formation turns on/off, per parameter:")
    lines.append("")
    lines.append("| Parameter | Bracket | Critical Value | Note |")
    lines.append("|---|---|---|---|")
    for param, result in critical_points.items():
        cv = result["critical_value"]
        cv_str = f"{cv:.6f}" if cv is not None else "none found"
        lines.append(
            f"| {param} | {result['bracket']} | {cv_str} | {result['note']} |"
        )
    lines.append("")

    lines.append("## Boundary Surface (spot-check)")
    lines.append("")
    lines.append(
        f"chi_out critical value at 5 representative (beta, sigma) points "
        f"(corners + center of the phase-diagram grid): "
        f"spread = {boundary['spread']:.6f}. {boundary['note']}"
        if boundary["spread"] is not None
        else "No critical chi_out found at the sampled points."
    )
    lines.append("")
    lines.append("| beta | sigma | chi_crit |")
    lines.append("|---|---|---|")
    for s in boundary["samples"]:
        cv = f"{s['chi_crit']:.6f}" if s["chi_crit"] is not None else "none"
        lines.append(f"| {s['beta']} | {s['sigma']} | {cv} |")
    lines.append("")
    lines.append(
        "For the full 144-point (beta, sigma) x 60-step chi_out surface, "
        "see full_boundary_surface.py / boundary_surface_viz.py."
    )
    lines.append("")

    lines.append("## Stability Band Samples")
    lines.append("")
    lines.append("| Seed | beta | sigma | apex_exists | apex_first_time | n_apex_pts | persistence_passed |")
    lines.append("|---|---|---|---|---|---|---|")
    for s in stability["samples"]:
        lines.append(
            f"| {s['seed']} | {s['params']['beta']:.4f} | {s['params']['sigma']:.4f} | "
            f"{s['apex_exists']} | {s['apex_first_time']} | {s['n_apex_pts']} | "
            f"{s['persistence_passed']} |"
        )
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    outfile = sys.argv[1] if len(sys.argv) > 1 else "apex_law_report.md"
    report = build_report()
    with open(outfile, "w") as f:
        f.write(report)
    print(f"Saved {outfile}")


if __name__ == "__main__":
    main()

"""Run the merge gate for one run directory and write merge_gate_result.json.

    python scripts/evaluate_merge_gate.py --run-dir reports/runs/<run-id>
        [--policy governance/governance_policy.json]
        [--run-root reports/runs]
        [--output reports/runs/<run-id>/merge_gate_result.json]

Reads provenance_status.json, validation_summary.json and status_checks.json from
the run directory. Exit code: 0 APPROVED, 1 BLOCKED, 2 usage error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluator import ROOT, evaluate  # noqa: E402


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-dir", required=True, type=Path)
    ap.add_argument("--policy", type=Path, default=ROOT / "governance" / "governance_policy.json")
    ap.add_argument("--run-root", type=Path, default=ROOT / "reports" / "runs")
    ap.add_argument("--output", type=Path)
    args = ap.parse_args(argv)

    policy_bytes = args.policy.read_bytes() if args.policy.is_file() else None
    policy = _load(args.policy) if policy_bytes is not None else None
    result = evaluate(
        policy=policy,
        provenance=_load(args.run_dir / "provenance_status.json"),
        summary=_load(args.run_dir / "validation_summary.json"),
        status=_load(args.run_dir / "status_checks.json"),
        run_dir=args.run_dir,
        run_root=args.run_root,
        policy_sha256=hashlib.sha256(policy_bytes).hexdigest() if policy_bytes is not None else None,
    )
    out = args.output or (args.run_dir / "merge_gate_result.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"decision: {result['decision']}  ({out})")
    for r in result["reasons"]:
        print(f"  - {r}")
    return 0 if result["decision"] == "APPROVED" else 1


if __name__ == "__main__":
    sys.exit(main())

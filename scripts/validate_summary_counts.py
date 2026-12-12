"""Cross-field checks on a validation summary that JSON Schema cannot express.

    python scripts/validate_summary_counts.py reports/runs/<run-id>/validation_summary.json

Exits 0 when the counts are consistent, 1 otherwise.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def check_counts(summary: dict) -> list[str]:
    """Return the count inconsistencies in summary ([] when consistent).

    Skipped tests are reported separately and are not part of total_tests.
    """
    errs = []
    total, passed, failed = summary.get("total_tests"), summary.get("passed"), summary.get("failed")
    p0_total, p0_passed = summary.get("p0_total"), summary.get("p0_passed")
    nums = {"total_tests": total, "passed": passed, "failed": failed,
            "p0_total": p0_total, "p0_passed": p0_passed}
    bad = [k for k, v in nums.items() if not isinstance(v, int) or isinstance(v, bool) or v < 0]
    if bad:
        return [f"non-negative integer required: {bad}"]
    if passed + failed != total:
        errs.append(f"passed ({passed}) + failed ({failed}) != total_tests ({total})")
    if p0_passed > p0_total:
        errs.append(f"p0_passed ({p0_passed}) > p0_total ({p0_total})")
    if p0_total > total:
        errs.append(f"p0_total ({p0_total}) > total_tests ({total})")
    return errs


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        summary = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"cannot read {argv[1]}: {e}", file=sys.stderr)
        return 1
    errs = check_counts(summary) if isinstance(summary, dict) else ["summary is not a JSON object"]
    for e in errs:
        print(e)
    print("counts consistent" if not errs else f"{len(errs)} inconsistency(ies)")
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""Combine the release check's result files into one pass/fail.

    python ci/merge_gate.py REPORT [REPORT ...] --out merge_gate_result.json

Each REPORT is a JSON result written by verify_manifest.py or verify_run.py.
The gate approves only if every report exists, is valid JSON and says
"ok": true. A missing report counts as a failure: it means the step that
should have written it did not finish.

The result file is written in every case, then the script exits 0 if approved
and 1 if not. On its own this only fails the CI job; it blocks a merge only
when the job is a required status check on the branch.
"""
import argparse
import json
import sys
from pathlib import Path


def read_report(path):
    if not path.is_file():
        return False, "report missing (the step did not finish)"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        return False, f"report is not valid JSON: {exc}"
    if not isinstance(data, dict) or not isinstance(data.get("ok"), bool):
        return False, "report has no boolean 'ok'"
    if not data["ok"]:
        codes = sorted({e.get("code", "?") for e in data.get("errors", []) if isinstance(e, dict)})
        return False, "check failed" + (f": {', '.join(codes)}" if codes else "")
    return True, "ok"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    inputs = []
    for report in args.reports:
        ok, reason = read_report(report)
        inputs.append({"report": str(report), "ok": ok, "reason": reason})
        print(f"{'ok  ' if ok else 'FAIL'} {report}: {reason}")
    approved = all(item["ok"] for item in inputs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"approved": approved, "inputs": inputs}, indent=2) + "\n",
                        encoding="utf-8")
    print("merge gate:", "APPROVED" if approved else "NOT APPROVED")
    return 0 if approved else 1


if __name__ == "__main__":
    sys.exit(main())

"""Check that the installed cold_fold_engine reproduces the published digests.

ci/golden.json is the single source of truth for the reference values.
Run it with `python -I` from outside the source tree, so the check uses the
installed package (for example the built wheel), not the local checkout:

    python -I path/to/ci/verify_run.py            # check organism and runtime
    python -I path/to/ci/verify_run.py runtime    # check one kind
    python -I path/to/ci/verify_run.py --report result.json

Exits 0 when everything matches, 1 otherwise. With --report, a JSON result
is written before exiting, whether the check passes or fails.
"""
import json
import sys
from pathlib import Path

import cold_fold_engine as cf

GOLDEN = Path(__file__).resolve().parent / "golden.json"


def check_organism(ref):
    summary = cf.CosmogenicEngine().run_to_completion()
    return {
        "final_state": (summary["final_state"], ref["final_state"]),
        "band_id": (summary["state"]["band_id"], ref["band_id"]),
        "digest": (summary["digest"], ref["digest"]),
    }


def check_runtime(ref):
    trace = cf.Runtime(perturbations=cf.DEFAULT_SCENARIO).run(ref["max_steps"])
    return {
        "steps": (len(trace), ref["steps"]),
        "digest": (trace.digest(), ref["digest"]),
    }


CHECKS = {"organism": check_organism, "runtime": check_runtime}


def main(argv):
    argv = list(argv)
    report = None
    if "--report" in argv:
        at = argv.index("--report")
        if at + 1 >= len(argv):
            print("--report needs a file path")
            return 2
        report = Path(argv[at + 1])
        del argv[at:at + 2]

    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    kinds = argv or list(CHECKS)
    errors = []
    print(f"cold_fold_engine {cf.__version__} from {Path(cf.__file__).parent}")
    if cf.__version__ != golden["version"]:
        print(f"FAIL version: installed {cf.__version__}, golden {golden['version']}")
        errors.append({"code": "version_mismatch", "path": None,
                       "detail": f"installed {cf.__version__}, golden {golden['version']}"})
    for kind in kinds:
        if kind not in CHECKS:
            print(f"unknown kind {kind!r}; choose from {', '.join(CHECKS)}")
            return 2
        for field, (got, want) in CHECKS[kind](golden[kind]).items():
            good = got == want
            if not good:
                errors.append({"code": "digest_mismatch" if field == "digest" else "value_mismatch",
                               "path": f"{kind}.{field}", "detail": f"got {got}, expected {want}"})
            print(f"{'ok  ' if good else 'FAIL'} {kind}.{field}: {got}" + ("" if good else f" (expected {want})"))
    if report is not None:
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps({
            "tool": "verify_run",
            "ok": not errors,
            "version": cf.__version__,
            "package_path": str(Path(cf.__file__).parent),
            "kinds": kinds,
            "errors": errors,
        }, indent=2) + "\n", encoding="utf-8")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Replay the default runtime five times and check it matches the published digest.

The reference value lives only in ci/golden.json, so a release changes one file.
"""
import json
from pathlib import Path

import cold_fold_engine as cf

GOLDEN = Path(__file__).resolve().parent.parent / "ci" / "golden.json"
ref = json.loads(GOLDEN.read_text(encoding="utf-8"))["runtime"]

digests = {
    cf.Runtime(perturbations=cf.DEFAULT_SCENARIO).run(ref["max_steps"]).digest()
    for _ in range(5)
}
assert len(digests) == 1, f"non-deterministic: {digests}"
digest = digests.pop()
assert digest == ref["digest"], f"digest {digest} != published {ref['digest']}"
print(f"5 replays, 1 digest: {digest}")
print("matches ci/golden.json")

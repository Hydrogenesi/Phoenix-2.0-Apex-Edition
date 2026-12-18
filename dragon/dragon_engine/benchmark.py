"""Time one full Dragon Engine loop and compare it with a stored limit.

    python -m dragon_engine.benchmark                 # print results
    python -m dragon_engine.benchmark --out bench.json --max-us 50

Exits 1 if the mean time per run() is above --max-us. The limit is loose on
purpose (about 18x the 2.77 microsecond figure measured on 17 Dec 2026), so
only a real slowdown fails CI, not a busy runner.
"""

import argparse
import json
import platform
import statistics
import sys
import time

from .ha_8_1_dragon import run


def measure(loops=200):
    per_run = []
    for _ in range(loops):
        start = time.perf_counter()
        for deg in range(72):
            run(deg)
        per_run.append((time.perf_counter() - start) / 72 * 1e6)
    return {
        "mean_us": statistics.mean(per_run),
        "median_us": statistics.median(per_run),
        "min_us": min(per_run),
        "max_us": max(per_run),
        "loops": loops,
        "python": platform.python_version(),
        "platform": platform.platform(),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--loops", type=int, default=200)
    parser.add_argument("--max-us", type=float, default=None,
                        help="fail if the mean microseconds per run() exceeds this")
    parser.add_argument("--out", default=None, help="write results as JSON here")
    args = parser.parse_args(argv)

    result = measure(args.loops)
    result["max_us_allowed"] = args.max_us
    text = json.dumps(result, indent=2)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    if args.max_us is not None and result["mean_us"] > args.max_us:
        print(f"benchmark: FAIL, mean {result['mean_us']:.2f} us > {args.max_us} us")
        return 1
    print("benchmark: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())

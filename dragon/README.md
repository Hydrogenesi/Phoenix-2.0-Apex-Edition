# HA_8.1_ Dragon Engine

N=3 Borromean knot over 71 degrees of magnitude, closed loop. G0 = 1, Canons 7, 8 and 9.
Author: James Paul Stanley Jr. Standard library only.

`dragon_engine/ha_8_1_dragon.py` is the sealed engine file (1 March 2026). It is
kept byte-for-byte except the two `SPLITS` degrees fixed on 20 Dec 2026 (see
"Split degrees"). The rest of the package only imports it.

```bash
cd dragon
pip install -e ".[test]"
python -m pytest -q                       # 28 checks
python -X utf8 -m dragon_engine.ha_8_1_dragon   # print the key degrees and the loop check (-X utf8 for the Windows console)
python -m dragon_engine.benchmark         # time one loop (about 3 microseconds per run)
python -c "import dragon_engine as d; print(d.trace_digest())"
```

## What the tests check

- The invariants G0 = 1, N = 3, Ma = 2,524,204 at every degree.
- The loop: degree 0 starts at the Planck length, degree 61 is the vessel wall
  (10^36 m), degree 71 returns to the seed and `loop_closed` turns true.
- Forward phase grows, reverse phase shrinks; all 16 laws at every degree.
- The power laws of Canon 7, the force states of Canon 8, seed-mode, vessel and
  sigil states of Canon 9.
- A SHA-256 digest of the whole loop, so any change to the output is seen.

## Split degrees

Until 20 Dec 2026 `SPLITS` listed THE GALAXY at degree 61 and VESSEL WALL at
degree 71, which disagreed with `run()`. The Conductor decided `run()` is right:
the vessel wall is degree 61 and the loop returns to the seed at degree 71.
`SPLITS` now has VESSEL WALL at 61 and THE GALAXY at 53, the degree where
`run()` reaches the galaxy radius (4.477e26 m). This is the one edit to the
sealed file; `tests/test_engine.py::test_split_degrees_match_run` checks it.

## Older scripts

`comprehensive_test_suite.py`, `runner_with_benchmarks.py` and
`integrated_pipeline.py` each carry their own embedded copy of the engine and
print a verdict without checking anything. They are replaced by this package
and are not copied in.

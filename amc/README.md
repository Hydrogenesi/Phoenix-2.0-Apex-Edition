# AMC: Apex Master Class

"(AMC) Apexed Master Class is the knot that will bind" (Conductor, 20 Dec 2026).
"QPE was my first reset on project; this should bind with Einstein's Engine and AMC" (Conductor, 26 Dec 2026).

AMC binds three fingers:

| Finger | What it is | Code |
| --- | --- | --- |
| qpe | Quantum Phoenix Engine, the first reset: eight beats from MERGE to APEX | `qpe/` |
| einstein | Einstein Engine: SPARK, RISE, SIGMA, TAU_OP, FORK, MERGE, CROWN | `tau/tau_runtime/einstein.py` |
| tau | TAU runtime: the 15 flow commands the operators dispatch to | `tau/tau_runtime/` |

The three, and the rules below, are a **proposed** template in `amc/binding.yaml`. DECISIONS.md still lists "which three" as open. Change the template, not the code.

## Cold Fold preregistration

The Cold Fold signatures study is registered on OSF: [doi.org/10.17605/OSF.IO/BE5KC](https://doi.org/10.17605/OSF.IO/BE5KC) (2026; a study plan, not peer review). It covers galaxy survey signatures and does not test AMC itself. [How to cite](../cold-fold-framework/docs/OSF_PREREGISTRATION.md).

## Conditions

An Einstein operator runs through the knot only when all of these hold. Otherwise the knot returns `BLOCKED` with the reasons and calls nothing.

| | Condition |
| --- | --- |
| C1 | First reset: QPE's run starts at MERGE. |
| C2 | Valid run: QPE moves only forward through its beats, never skipping one. |
| C3 | Fold formed: SPARK to MERGE wait for QPE's ABSOLUTE_ZERO, reached from DIVIDE. Arrested division is the Cold Fold (DECISIONS.md, 14 Dec), and TAU already refuses INIT_CORE until the fold forms. |
| C4 | Crown at apex: CROWN waits for QPE's APEX. |
| C5 | Order: operators run SPARK, RISE, SIGMA, TAU_OP, FORK, MERGE, CROWN, each once. |
| C6 | Bound: QPE at APEX, all seven operators succeeded, and TAU completed its whole flow. |

```python
from quantum_phoenix import Phoenix
from amc import AMCKnot

knot = AMCKnot(qpe=Phoenix(), einstein=einstein_engine)   # an EinsteinEngine with TAU attached
knot.check("SPARK")        # unmet conditions, [] when it may run
knot.invoke("SPARK", payloads)
knot.status()              # {"bound": ..., "unmet": [...], ...}
```

## Tests

```bash
pip install -e ../cold-fold-engine -e ../tau -e ../qpe -e ".[test]"
python -m pytest -q
```

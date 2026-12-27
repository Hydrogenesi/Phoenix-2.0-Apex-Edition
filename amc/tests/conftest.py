import importlib.util
import json
from pathlib import Path

import pytest
from quantum_phoenix import Phoenix
from tau_runtime import ColdFoldRoot, TauRuntime
from tau_runtime.einstein import EinsteinEngine
from tau_runtime.spec import load_spec

TAU = Path(__file__).resolve().parents[2] / "tau"

_spec = importlib.util.spec_from_file_location("apex_engine_amc", TAU.parent / "tools" / "apex_engine.py")
apex_engine = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(apex_engine)

# QPE's canonical eight beats (qpe/examples/full_journey.py)
EIGHT_BEATS = [
    ("stress_align", "apex_stable"), ("stress_align", "apex_stable"),
    ("dynamo", "plates"), ("dynamo", "plates"), ("dynamo", "plates"),
    ("collapse", "hollow"), ("freeze", "lock"), ("none", "none"),
]
EINSTEIN_ORDER = ["SPARK", "RISE", "SIGMA", "TAU_OP", "FORK", "MERGE", "CROWN"]


def run_beats(qpe, n):
    for a, b in EIGHT_BEATS[:n]:
        qpe.step(a, b)
    return qpe


def payloads(state):
    """A payload per TAU command from the state's own values (as tau/tests/test_einstein.py does)."""
    out = {}
    for name, cmd in load_spec().commands.items():
        layer = state[cmd.layer]
        out[name] = {v: layer[v] for v in cmd.variables if v in layer}
    out["INIT_CORE"] = {"core_integrity": state["core"]["core_integrity"]}
    return out


@pytest.fixture
def nominal():
    return json.loads((TAU / "examples" / "state-nominal.example.json").read_text(encoding="utf-8"))


@pytest.fixture
def parts(nominal):
    tau = TauRuntime(nominal, cold_fold=ColdFoldRoot.run())
    einstein = EinsteinEngine(tau, apex_engine.ApexEngine())
    return Phoenix(), einstein, payloads(nominal)

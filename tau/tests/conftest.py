import json
import pathlib
import sys

import pytest

TAU = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TAU))
EXAMPLES = TAU / "examples"


def load_example(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


@pytest.fixture
def nominal():
    return load_example("state-nominal.example.json")


@pytest.fixture
def with_invariants():
    return load_example("state-with-invariants.example.json")

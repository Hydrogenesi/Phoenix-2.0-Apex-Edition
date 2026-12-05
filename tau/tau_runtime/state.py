"""TAU runtime state model.

A ``TauState`` holds one state document shaped by
``schemas/tau-state-v1.1.0.schema.json``: the four layers ``core`` (◎ 8800),
``apex_engine`` (▲ 7100), ``geometry`` (∞ 8100), ``shell`` (◯ 8900) and the
optional ``invariants`` (Ω Σ Φ).

The state is never changed in place. ``with_updates`` returns a new state, so a
failed command can simply discard it.
"""
from __future__ import annotations

import copy
import json
import pathlib
from typing import Any, Mapping

from .spec import INVARIANT_ALIASES, load_spec
from .validator import rule_violations, schema_errors, validate

LAYERS = ("core", "apex_engine", "geometry", "shell")


class TauState:
    __slots__ = ("_data",)

    def __init__(self, data: Mapping[str, Any]):
        self._data = copy.deepcopy(dict(data))

    # construction -------------------------------------------------------
    @classmethod
    def from_file(cls, path: str | pathlib.Path) -> "TauState":
        return cls(json.loads(pathlib.Path(path).read_text(encoding="utf-8")))

    # access -------------------------------------------------------------
    def to_dict(self) -> dict:
        return copy.deepcopy(self._data)

    def layer(self, key: str) -> dict:
        if key not in LAYERS:
            raise KeyError(key)
        return copy.deepcopy(self._data[key])

    def get(self, layer: str, variable: str) -> Any:
        return copy.deepcopy(self._data[layer][variable])

    @property
    def invariants(self) -> dict | None:
        inv = self._data.get("invariants")
        return copy.deepcopy(inv) if inv is not None else None

    # validation ---------------------------------------------------------
    def schema_errors(self) -> list[str]:
        return schema_errors(self._data)

    def rule_violations(self, context: str = "all") -> list[str]:
        return rule_violations(self._data, context)

    def validate(self, context: str = "all") -> list[str]:
        return validate(self._data, context)

    # transitions --------------------------------------------------------
    def with_updates(self, layer: str, values: Mapping[str, Any],
                     invariants: Mapping[str, Any] | None = None) -> "TauState":
        """New state with ``values`` written to ``layer``.

        Σ.cohesion, Σ.stability and Φ.phase carry the same value as
        field_cohesion, geometry_stability and operator_phase (rule C5), so when
        one of those runtime variables is written and invariants are present,
        the matching invariant field is written too.

        ``invariants``, if given, replaces the Ω Σ Φ objects (LOAD_INVARIANTS).
        """
        allowed = load_spec().layers[layer]["state"]
        unknown = set(values) - set(allowed)
        if unknown:
            raise KeyError(f"{sorted(unknown)} not in {layer} state {list(allowed)}")
        data = copy.deepcopy(self._data)
        if invariants is not None:
            data["invariants"] = copy.deepcopy(dict(invariants))
        data[layer].update(copy.deepcopy(dict(values)))
        if "invariants" in data:
            for var in values:
                alias = INVARIANT_ALIASES.get((layer, var))
                if alias and alias[0] in data["invariants"]:
                    data["invariants"][alias[0]][alias[1]] = copy.deepcopy(values[var])
        return TauState(data)

    def diff(self, other: "TauState") -> dict:
        """Changed values, ``{layer: {variable: new_value}}``, from self to ``other``."""
        delta: dict[str, Any] = {}
        for key in LAYERS:
            ch = {k: v for k, v in other._data[key].items() if self._data[key].get(k) != v}
            if ch:
                delta[key] = copy.deepcopy(ch)
        if self._data.get("invariants") != other._data.get("invariants"):
            delta["invariants"] = copy.deepcopy(other._data.get("invariants"))
        return delta

    def __eq__(self, other: object) -> bool:
        return isinstance(other, TauState) and self._data == other._data

    def __repr__(self) -> str:
        return f"TauState({self._data!r})"

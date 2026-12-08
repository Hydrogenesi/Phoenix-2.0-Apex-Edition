"""TAU specification loaded from the schema files in ``tau/schemas/``.

Nothing here defines new TAU content. Layers, commands, command-to-variable
mappings, diagnostics and overrides all come from ``tau_schema.yaml``; the
command flow comes from the Command Dependency Graph in
``docs/TAU_UNIFIED_SCHEMA.md`` (section 5).
"""
from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass
from functools import lru_cache

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _schema_dir() -> pathlib.Path:
    """tau/schemas/ in the source tree and editable installs;
    tau_runtime/schemas/ when installed from a built wheel."""
    candidates = (ROOT / "schemas", pathlib.Path(__file__).resolve().parent / "schemas")
    for d in candidates:
        if (d / "tau_schema.yaml").is_file():
            return d
    raise FileNotFoundError(f"TAU schemas not found in {[str(c) for c in candidates]}")


SCHEMA_DIR = _schema_dir()
STATE_SCHEMA_PATH = SCHEMA_DIR / "tau-state-v1.1.0.schema.json"
SPEC_YAML_PATH = SCHEMA_DIR / "tau_schema.yaml"

# tau_schema.yaml names the apex layer "apex"; the state schema and the
# v1.0.0/v1.1.0 architecture instances name it "apex_engine".
STATE_KEY = {"core": "core", "apex": "apex_engine", "geometry": "geometry", "shell": "shell"}

# Command Dependency Graph (TAU_UNIFIED_SCHEMA.md section 5), in order.
COMMAND_FLOW = (
    "INIT_CORE", "LOAD_INVARIANTS", "SPIN_UP", "STABILIZE_CORE",
    "PULSE_APEX", "FIELD_UPDATE", "ROUTE_SIGNAL", "SYNC_APEX",
    "GENERATE_HARMONICS", "ECHO_GEOMETRY", "PHASE_LOCK", "DAMPEN_WAVES",
    "EXPOSE_STATE", "INTERFACE_UPDATE", "SEAL_BOUNDARY",
)
# "Not in the flow: checks and on-demand commands, placement not yet specified."
OFF_FLOW = ("CHECK_NUCLEUS", "VALIDATE_OPERATOR", "CHECK_GEOMETRY", "BREATH_SHELL", "CHECK_BOUNDARY")

# Σ and Φ fields that carry the same value as a runtime variable
# (Conductor's decision 2026-12-05, x-tau-alias in the state schema, rule C5).
INVARIANT_ALIASES = {
    ("apex_engine", "field_cohesion"): ("sigma", "cohesion"),
    ("geometry", "geometry_stability"): ("sigma", "stability"),
    ("apex_engine", "operator_phase"): ("phi", "phase"),
}


@dataclass(frozen=True)
class Command:
    name: str
    layer: str            # state key: core | apex_engine | geometry | shell
    symbol: str
    code: int
    variables: tuple[str, ...]

    @property
    def read_only(self) -> bool:
        """CHECK_* commands read their variables and change nothing."""
        return self.name.startswith("CHECK_")

    @property
    def predecessor(self) -> str | None:
        if self.name not in COMMAND_FLOW:
            return None
        i = COMMAND_FLOW.index(self.name)
        return COMMAND_FLOW[i - 1] if i else None


@dataclass(frozen=True)
class Diagnostic:
    name: str
    layer: str
    corrective_command: str
    escalation_override: str
    rules: tuple[str, ...] = ()       # C-rules bound to this diagnostic (tau_schema.yaml)


@dataclass(frozen=True)
class Spec:
    version: str
    layers: dict[str, dict]           # state key -> {symbol, name, code, state}
    commands: dict[str, Command]
    diagnostics: tuple[Diagnostic, ...]
    overrides: dict[str, str]         # override name -> state key
    root_gates: tuple[str, ...] = ()  # commands that wait for the Cold Fold (root.gates)
    # Cold Fold output -> ◎ core variable, handed over once at INIT_CORE
    # (root.output_to_core_mapping; null entries are not mapped yet)
    root_handoff: tuple[tuple[str, str], ...] = ()
    # Cold Fold outputs recorded in INIT_CORE's hand-off record without setting
    # any core variable (root.recorded_at_handoff)
    root_recorded: tuple[str, ...] = ()
    # C-rules deliberately bound to no diagnostic, with the reason (unbound_rules)
    unbound_rules: tuple[tuple[str, str], ...] = ()


OVERRIDE_SEMANTICS = {"blocks": "write_commands_on_own_layer",
                      "allows": ["read_only_checks", "diagnostics", "other_layers"],
                      "ends_with": "release_override"}


def check_rule_binding(diags, unbound: dict, rules: dict) -> None:
    """Every C-rule is bound to exactly one diagnostic of its own layer, or listed
    in ``unbound`` with a reason. ``rules`` is ``validator.RULES``."""
    bound = [r for d in diags for r in d.rules]
    assert len(bound) == len(set(bound)), f"a C-rule is bound to more than one diagnostic: {bound}"
    for d in diags:
        for r in d.rules:
            assert r in rules, f"{d.name} names unknown rule {r}"
            assert rules[r][0] == d.layer, f"{d.name} ({d.layer}) cannot own {r} ({rules[r][0]})"
    for r, why in unbound.items():
        assert r in rules, f"unbound_rules names unknown rule {r}"
        assert why, f"unbound rule {r} needs a reason"
    assert not set(bound) & set(unbound), f"rule both bound and unbound: {set(bound) & set(unbound)}"
    missing = set(rules) - set(bound) - set(unbound)
    assert not missing, f"C-rule(s) with no diagnostic and no recorded reason: {sorted(missing)}"


@lru_cache(maxsize=1)
def load_spec() -> Spec:
    raw = yaml.safe_load(SPEC_YAML_PATH.read_text(encoding="utf-8"))
    layers, commands = {}, {}
    for eng in raw["engine"]:
        key = STATE_KEY[eng["id"]]
        layers[key] = {"symbol": eng["symbol"], "name": eng["name"], "code": eng["code"],
                       "state": tuple(eng["state"])}
        for cname, vars_ in eng["commands"].items():
            commands[cname] = Command(cname, key, eng["symbol"], eng["code"], tuple(vars_))
    diags = tuple(Diagnostic(d["name"], STATE_KEY[d["layer"]], d["corrective_command"],
                             d["escalation_override"], tuple(d.get("rules") or ()))
                  for d in raw["diagnostics"])
    unbound = dict(raw.get("unbound_rules") or {})
    from .validator import RULES          # local import: validator imports this module
    check_rule_binding(diags, unbound, RULES)
    assert raw.get("override_semantics") == OVERRIDE_SEMANTICS, \
        "override_semantics in tau_schema.yaml no longer matches what the dispatcher does"
    overrides = {d.escalation_override: d.layer for d in diags}
    assert set(overrides) == set(raw["overrides"]), "override list and diagnostic table disagree"
    assert set(COMMAND_FLOW) | set(OFF_FLOW) == set(commands), "command flow does not cover the command set"
    gates = (raw.get("root") or {}).get("gates") or {}
    for gated, condition in gates.items():
        assert gated in commands, f"root gate names unknown command {gated}"
        assert condition == "fold formed", f"unsupported root gate condition {condition!r}"
    from .cold_fold import FOLD_OUTPUTS   # local import: cold_fold needs no spec
    mapping = (raw.get("root") or {}).get("output_to_core_mapping") or {}
    for out in mapping:
        assert out in FOLD_OUTPUTS, f"root.output_to_core_mapping names unknown output {out!r}"
    handoff = tuple((out, var) for out, var in mapping.items() if var is not None)
    for out, var in handoff:
        assert var in layers["core"]["state"], f"root output {out} maps to unknown core variable {var}"
    assert len({var for _, var in handoff}) == len(handoff), "two root outputs map to one core variable"
    recorded = tuple((raw.get("root") or {}).get("recorded_at_handoff") or ())
    for out in recorded:
        assert out in FOLD_OUTPUTS, f"root.recorded_at_handoff names unknown output {out!r}"
    assert not set(recorded) & {out for out, _ in handoff}, "a root output is both mapped and recorded-only"
    return Spec(str(raw["schema_version"]), layers, commands, diags, overrides, tuple(gates), handoff,
                recorded, tuple(unbound.items()))


@lru_cache(maxsize=1)
def load_state_schema() -> dict:
    return json.loads(STATE_SCHEMA_PATH.read_text(encoding="utf-8"))

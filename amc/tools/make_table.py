"""Write amc/binding.csv and the wiki page AMC-Binding.md from binding.yaml.

The CSV is the table form of the binding: one row per step of the waltz, in run
order. binding.yaml stays the source; tests/test_table.py fails if the CSV is
out of date. Run from the repo root:

    python amc/tools/make_table.py            # rewrites amc/binding.csv
    python amc/tools/make_table.py --wiki DIR # also writes DIR/AMC-Binding.md
"""
from __future__ import annotations

import argparse
import csv
import io
from pathlib import Path

import yaml

AMC = Path(__file__).resolve().parents[1]
ROOT = AMC.parent
BINDING = AMC / "amc" / "binding.yaml"
SCHEMA = ROOT / "tau" / "schemas" / "tau_schema.yaml"
CSV_PATH = AMC / "binding.csv"

COLUMNS = ["step", "finger", "name", "waits_for", "runs", "conditions", "status"]

QPE_NOTES = {
    "MERGE": "C1: every run starts here (the first reset)",
    "DIVIDE": "C2: stay or take the next beat only",
    "ABSOLUTE_ZERO": "C3: entered from DIVIDE = arrested division, the Cold Fold",
    "APEX": "C4: CROWN waits for this beat",
}


def _mapping() -> dict[str, list[str]]:
    schema = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))
    for value in schema.values():
        if isinstance(value, dict):
            for sub in value.values():
                if isinstance(sub, dict) and "command_mapping" in sub:
                    return sub["command_mapping"]
    raise KeyError("command_mapping not found in tau_schema.yaml")


def rows() -> list[dict[str, str]]:
    b = yaml.safe_load(BINDING.read_text(encoding="utf-8"))
    mapping = _mapping()
    out: list[dict[str, str]] = []
    status = b["status"]
    for beat in b["qpe_order"]:
        out.append({"finger": "qpe", "name": beat, "waits_for": "",
                    "runs": "", "conditions": QPE_NOTES.get(beat, "C2: stay or take the next beat only")})
    for op in b["einstein_order"]:
        gate = b["unlocks"][op]
        cond = "C5: in order, once; " + ("C4: crown at APEX" if gate == "APEX" else "C3: fold formed")
        out.append({"finger": "einstein", "name": op, "waits_for": f"qpe:{gate}",
                    "runs": " ".join(mapping[op]), "conditions": cond})
    out.append({"finger": "tau", "name": "BOUND", "waits_for": "qpe:APEX + all 7 operators",
                "runs": "15 flow commands completed", "conditions": "C6: status()['bound'] is True"})
    for i, r in enumerate(out, 1):
        r["step"] = str(i)
        r["status"] = status
    return out


def to_csv() -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows())
    return buf.getvalue()


def to_wiki() -> str:
    b = yaml.safe_load(BINDING.read_text(encoding="utf-8"))
    lines = [
        "# AMC Binding: QPE, the Einstein Engine and TAU",
        "",
        (f"**Status: {b['status'].upper()}.** AMC (Apex Master Class) is the knot that binds a three-finger waltz. "
        "This page is generated from `amc/amc/binding.yaml` in the repo; the same table is in `amc/binding.csv`. "
        "Edit the YAML, not this page."),
        "",
        "## The three fingers",
        "",
        "| Finger | Name | Role | Code |",
        "| --- | --- | --- | --- |",
    ]
    for f in b["fingers"]:
        lines.append(f"| {f['id']} | {f['name']} | {f['role']} | `{f['source']}` |")
    lines += ["", "## The waltz, step by step", "",
              "| " + " | ".join(COLUMNS) + " |", "| " + " | ".join("---" for _ in COLUMNS) + " |"]
    for r in rows():
        lines.append("| " + " | ".join(r[c] for c in COLUMNS) + " |")
    lines += [
        "", "## Conditions", "",
        "1. **C1 first reset:** QPE's run starts at MERGE.",
        "2. **C2 valid run:** QPE stays on a beat or takes the next one; no skips, no going back.",
        "3. **C3 fold formed:** SPARK to MERGE wait for ABSOLUTE_ZERO, entered from DIVIDE (arrested division, the Cold Fold).",
        "4. **C4 crown at apex:** CROWN waits for QPE's APEX.",
        "5. **C5 order:** operators run SPARK to CROWN, each once.",
        "6. **C6 bound:** QPE at APEX, all 7 operators succeeded, TAU finished its 15 flow commands.",
        "", "If any condition fails, the knot returns BLOCKED with the reasons and runs nothing.",
        "", "## Still open", "",
        ("Which three fingers AMC binds is an open question in `DECISIONS.md`. "
        "Accept this draft by setting `status: accepted` in `binding.yaml`."),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wiki", type=Path)
    a = ap.parse_args()
    CSV_PATH.write_text(to_csv(), encoding="utf-8", newline="")
    if a.wiki:
        (a.wiki / "AMC-Binding.md").write_text(to_wiki(), encoding="utf-8")


if __name__ == "__main__":
    main()

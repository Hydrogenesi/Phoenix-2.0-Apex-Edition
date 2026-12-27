"""binding.csv is the table form of binding.yaml and must match it."""
import importlib.util
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "make_table.py"
spec = importlib.util.spec_from_file_location("make_table", TOOL)
make_table = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_table)


def test_csv_is_up_to_date():
    assert make_table.CSV_PATH.read_text(encoding="utf-8") == make_table.to_csv(), (
        "amc/binding.csv is out of date: run python amc/tools/make_table.py")


def test_table_covers_the_waltz():
    rows = make_table.rows()
    assert [r["name"] for r in rows if r["finger"] == "einstein"] == [
        "SPARK", "RISE", "SIGMA", "TAU_OP", "FORK", "MERGE", "CROWN"]
    assert rows[0]["name"] == "MERGE" and rows[-1]["name"] == "BOUND"
    assert {r["status"] for r in rows} == {"proposed"}


def test_wiki_page_has_every_row():
    page = make_table.to_wiki()
    assert all(f"| {r['step']} | {r['finger']} | {r['name']} |" in page for r in make_table.rows())

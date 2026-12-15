"""Apex Engine state: validation, atomic saving and CLI error handling.

Covers tools/apex_engine.py: validate_state(), ApexEngine.load/save/activate,
and main(). FLQG stage order and the CLI's output text are unchanged; these
tests only check how state is checked, written and reported.
"""
import importlib.util
import json
import os

import pytest
from conftest import TAU

from tau_runtime import FAILED
from tau_runtime.einstein import EinsteinEngine

_spec = importlib.util.spec_from_file_location("apex_engine_state", TAU.parent / "tools" / "apex_engine.py")
ae = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ae)

T1 = "2026-12-15T10:00:00+00:00"
T2 = "2026-12-15T10:05:00+00:00"


def rec(stage, timestamp):
    s = ae.STAGES[stage]
    return {"stage": stage, "status": "ACTIVE", "input": s["input"], "output": s["output"],
            "energy": s["energy"], "transition": s["transition"], "timestamp": timestamp}


def doc(*records):
    return {"source": ae.SOURCE, "activated": list(records)}


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def leftovers(folder):
    return [p.name for p in folder.iterdir() if p.name.endswith(".tmp")]


# validate_state -------------------------------------------------------------
def test_valid_state_is_returned_as_a_copy():
    data = doc(rec("FLQG1", T1), rec("FLQG2", T2))
    out = ae.validate_state(data)
    assert out == data
    assert out is not data and out["activated"] is not data["activated"]
    assert out["activated"][0] is not data["activated"][0]


def test_empty_state_and_missing_source_are_valid():
    assert ae.validate_state({"activated": []}) == doc()


def test_z_suffix_timestamp_is_accepted():
    ae.validate_state(doc(rec("FLQG1", "2026-12-15T10:00:00Z")))


@pytest.mark.parametrize("data, match", [
    ([], "JSON object"),
    ("x", "JSON object"),
    ({}, "missing key 'activated'"),
    ({"activated": [], "extra": 1}, "unexpected keys"),
    ({"source": "elsewhere.md", "activated": []}, "source"),
    ({"activated": {}}, "must be a list"),
    ({"activated": ["FLQG1"]}, "must be an object"),
])
def test_malformed_documents(data, match):
    with pytest.raises(ae.StateError, match=match):
        ae.validate_state(data)


def _bad(**changes):
    r = rec("FLQG1", T1)
    r.update(changes)
    return r


@pytest.mark.parametrize("record, match", [
    ({k: v for k, v in rec("FLQG1", T1).items() if k != "timestamp"}, "missing keys"),
    ({**rec("FLQG1", T1), "note": "x"}, "unexpected keys"),
    (_bad(stage="FLQG9"), "not an Apex stage"),
    (_bad(stage="flqg1"), "not an Apex stage"),
    (_bad(stage=1), "not an Apex stage"),
    (_bad(status="ERROR"), "status must be ACTIVE"),
    (_bad(output="Q₂ (harmonic space)"), "output"),
    (_bad(energy="E₁"), "energy"),
    (_bad(timestamp="2026-12-15T10:00:00"), "no timezone"),
    (_bad(timestamp="yesterday"), "not ISO 8601"),
    (_bad(timestamp=1765792800), "must be a string"),
])
def test_bad_records(record, match):
    with pytest.raises(ae.StateError, match=match):
        ae.validate_state(doc(record))


def test_duplicate_stage_is_rejected():
    with pytest.raises(ae.StateError, match="activated twice"):
        ae.validate_state(doc(rec("FLQG1", T1), rec("FLQG1", T2)))


def test_flqg2_before_flqg1_is_rejected():
    with pytest.raises(ae.StateError, match="recorded before FLQG1"):
        ae.validate_state(doc(rec("FLQG2", T1), rec("FLQG1", T2)))


def test_timestamps_must_not_go_backwards():
    with pytest.raises(ae.StateError, match="earlier than"):
        ae.validate_state(doc(rec("FLQG1", T2), rec("FLQG2", T1)))


def test_timestamps_compare_across_offsets():
    # 10:30 at -08:00 is 18:30 UTC, after 10:05 UTC
    ae.validate_state(doc(rec("FLQG1", T2), rec("FLQG2", "2026-12-15T10:30:00-08:00")))
    with pytest.raises(ae.StateError, match="earlier than"):
        ae.validate_state(doc(rec("FLQG1", T2), rec("FLQG2", "2026-12-15T10:30:00+08:00")))


# In-memory state --------------------------------------------------------------
def test_constructor_validates():
    with pytest.raises(ae.StateError):
        ae.ApexEngine([rec("FLQG2", T1)])


def test_constructor_copies_records():
    records = [rec("FLQG1", T1)]
    engine = ae.ApexEngine(records)
    records[0]["stage"] = "FLQG9"
    records.append(rec("FLQG2", T2))
    assert engine.activated == [rec("FLQG1", T1)]


def test_returned_record_is_a_copy():
    engine = ae.ApexEngine()
    r = engine.activate("FLQG1", T1)
    r["stage"] = "FLQG9"
    assert engine.activated[0]["stage"] == "FLQG1"


def test_activate_refuses_corrupt_in_memory_state():
    engine = ae.ApexEngine()
    engine.activate("FLQG1", T1)
    engine.activated[0]["output"] = "tampered"
    with pytest.raises(ae.StateError):
        engine.activate("FLQG2", T2)
    assert len(engine.activated) == 1


def test_activate_rejects_naive_timestamp():
    engine = ae.ApexEngine()
    r = engine.activate("FLQG1", "2026-12-15T10:00:00")
    assert r["status"] == "ERROR" and "no timezone" in r["detail"]
    assert engine.activated == []


def test_activate_rejects_timestamp_before_last_activation():
    engine = ae.ApexEngine()
    engine.activate("FLQG1", T2)
    r = engine.activate("FLQG2", T1)
    assert r["status"] == "ERROR" and "earlier than" in r["detail"]
    assert not engine.is_active("FLQG2")


def test_default_timestamp_is_utc_with_offset():
    engine = ae.ApexEngine()
    r = engine.activate("FLQG1")
    assert ae.parse_timestamp(r["timestamp"]).utcoffset().total_seconds() == 0


def test_einstein_engine_reports_corrupt_apex_state_as_failure():
    apex = ae.ApexEngine()
    apex.activate("FLQG1", T1)
    apex.activated.append({"stage": "junk"})
    ee = EinsteinEngine(apex=apex, mapping={"CROWN": ["apex:FLQG2"]})
    r = ee.invoke("CROWN")
    assert r["status"] == FAILED
    assert "Apex state is invalid" in r["steps"][0]["result"]["detail"]


# Saving ------------------------------------------------------------------------
def test_save_and_load_round_trip(tmp_path):
    st = tmp_path / "state.json"
    engine = ae.ApexEngine()
    engine.activate("FLQG1", T1)
    engine.activate("FLQG2", T2)
    engine.save(st)
    assert json.loads(st.read_text(encoding="utf-8")) == doc(rec("FLQG1", T1), rec("FLQG2", T2))
    assert ae.ApexEngine.load(st).activated == engine.activated
    assert leftovers(tmp_path) == []


def test_load_reads_file_written_by_the_earlier_draft(tmp_path):
    st = tmp_path / "state.json"
    st.write_text(json.dumps(doc(rec("FLQG1", T1)), ensure_ascii=False, indent=2), encoding="utf-8")
    assert ae.ApexEngine.load(st).is_active("FLQG1")


def test_missing_file_is_empty_state(tmp_path):
    assert ae.ApexEngine.load(tmp_path / "none.json").activated == []


def test_save_fsyncs_before_replacing(tmp_path, monkeypatch):
    calls = []
    real_fsync, real_replace = os.fsync, os.replace
    monkeypatch.setattr(ae.os, "fsync", lambda fd: (calls.append("fsync"), real_fsync(fd))[1])
    monkeypatch.setattr(ae.os, "replace", lambda a, b: (calls.append("replace"), real_replace(a, b))[1])
    ae.ApexEngine().save(tmp_path / "state.json")
    assert calls[:2] == ["fsync", "replace"]


def test_temp_file_is_in_the_destination_folder(tmp_path, monkeypatch):
    seen = []
    real_replace = os.replace
    monkeypatch.setattr(ae.os, "replace", lambda a, b: (seen.append(a), real_replace(a, b))[1])
    ae.ApexEngine().save(tmp_path / "state.json")
    assert os.path.dirname(seen[0]) == str(tmp_path)


@pytest.mark.parametrize("fail_at", ["fsync", "replace"])
def test_failed_save_keeps_previous_file_and_cleans_up(tmp_path, monkeypatch, fail_at):
    st = tmp_path / "state.json"
    first = ae.ApexEngine()
    first.activate("FLQG1", T1)
    first.save(st)
    before = st.read_bytes()

    def boom(*_a, **_k):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(ae.os, fail_at, boom)
    first.activate("FLQG2", T2)
    with pytest.raises(OSError):
        first.save(st)
    assert st.read_bytes() == before
    assert leftovers(tmp_path) == []


def test_interrupted_save_keeps_previous_file(tmp_path, monkeypatch):
    st = tmp_path / "state.json"
    ae.ApexEngine().save(st)
    before = st.read_bytes()

    def interrupt(*_a, **_k):
        raise KeyboardInterrupt

    monkeypatch.setattr(ae.os, "replace", interrupt)
    with pytest.raises(KeyboardInterrupt):
        ae.ApexEngine([rec("FLQG1", T1)]).save(st)
    assert st.read_bytes() == before
    assert leftovers(tmp_path) == []


def test_save_refuses_invalid_state_and_leaves_file(tmp_path):
    st = tmp_path / "state.json"
    engine = ae.ApexEngine()
    engine.activate("FLQG1", T1)
    engine.save(st)
    before = st.read_bytes()
    engine.activated.append(rec("FLQG1", T2))
    with pytest.raises(ae.StateError, match="activated twice"):
        engine.save(st)
    assert st.read_bytes() == before
    assert leftovers(tmp_path) == []


def test_directory_fsync_failure_is_ignored(tmp_path, monkeypatch):
    real_open = os.open

    def no_dir_open(path, flags, *a):
        if os.path.isdir(path):
            raise PermissionError(13, "denied")
        return real_open(path, flags, *a)

    monkeypatch.setattr(ae.os, "open", no_dir_open)
    ae.ApexEngine().save(tmp_path / "state.json")
    assert (tmp_path / "state.json").exists()


# Loading -------------------------------------------------------------------------
@pytest.mark.parametrize("content", ["{not json", "", "\xff\xfe".encode("latin-1")])
def test_load_rejects_unreadable_json(tmp_path, content):
    st = tmp_path / "state.json"
    if isinstance(content, bytes):
        st.write_bytes(content)
    else:
        st.write_text(content, encoding="utf-8")
    with pytest.raises(ae.StateError, match="not valid JSON"):
        ae.ApexEngine.load(st)


def test_load_rejects_inconsistent_state(tmp_path):
    st = tmp_path / "state.json"
    write(st, doc(rec("FLQG2", T1)))
    with pytest.raises(ae.StateError, match="recorded before FLQG1"):
        ae.ApexEngine.load(st)


# CLI ---------------------------------------------------------------------------
def test_cli_reports_corrupt_state_without_traceback(tmp_path, capsys):
    st = tmp_path / "state.json"
    st.write_text("{not json", encoding="utf-8")
    assert ae.main(["--activate", "FLQG1", "--state", str(st)]) == 2
    err = capsys.readouterr().err
    assert "invalid state" in err and str(st) in err and "Traceback" not in err
    assert st.read_text(encoding="utf-8") == "{not json"


def test_cli_status_reports_invalid_state(tmp_path, capsys):
    st = tmp_path / "state.json"
    write(st, doc(rec("FLQG1", "2026-12-15T10:00:00")))
    assert ae.main(["--status", "--state", str(st)]) == 2
    assert "no timezone" in capsys.readouterr().err


def test_cli_reports_io_error(tmp_path, capsys):
    folder = tmp_path / "is_a_dir"
    folder.mkdir()
    assert ae.main(["--status", "--state", str(folder)]) == 2
    assert "cannot use state file" in capsys.readouterr().err


def test_cli_clear_state_recovers_corrupt_file(tmp_path, capsys):
    st = tmp_path / "state.json"
    st.write_text("{not json", encoding="utf-8")
    assert ae.main(["--clear-state", "--state", str(st)]) == 0
    assert json.loads(st.read_text(encoding="utf-8")) == doc()
    assert ae.main(["--activate", "FLQG1", "--state", str(st)]) == 0


def test_cli_stage_order_unchanged(tmp_path):
    st = tmp_path / "state.json"
    assert ae.main(["--activate", "FLQG2", "--state", str(st)]) == 1
    assert not st.exists()
    assert ae.main(["--activate", "FLQG1", "--state", str(st)]) == 0
    assert ae.main(["--activate", "FLQG1", "--state", str(st)]) == 1
    assert ae.main(["--activate", "FLQG2", "--state", str(st)]) == 0
    assert [r["stage"] for r in ae.ApexEngine.load(st).activated] == ["FLQG1", "FLQG2"]

"""Exit codes and result files of the release-check tools in ci/.

Each tool is run as a subprocess, the way CI runs it. These tests need the
source checkout's ci/ folder; when the tests run from a copied tests/ folder
against an installed wheel, they skip.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CI = ROOT / "ci"

pytestmark = pytest.mark.skipif(not (CI / "verify_manifest.py").exists(),
                                reason="source checkout ci/ folder not present")


def run(script, *args):
    return subprocess.run([sys.executable, str(CI / script), *map(str, args)],
                          capture_output=True, text=True)


@pytest.fixture
def dist(tmp_path):
    folder = tmp_path / "dist"
    folder.mkdir()
    (folder / "pkg-1.0-py3-none-any.whl").write_bytes(b"wheel bytes")
    (folder / "pkg-1.0.tar.gz").write_bytes(b"sdist bytes, a little longer")
    return folder


@pytest.fixture
def manifest(dist, tmp_path):
    out = tmp_path / "manifest.json"
    result = run("generate_manifest.py", dist, "--out", out, "--commit", "abc123")
    assert result.returncode == 0, result.stdout + result.stderr
    return out


def verify(manifest, dist, tmp_path, *extra):
    report = tmp_path / "result.json"
    result = run("verify_manifest.py", manifest, "--dir", dist, "--report", report, *extra)
    data = json.loads(report.read_text(encoding="utf-8"))
    return result.returncode, data, {e["code"] for e in data["errors"]}


def edit(manifest, change):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    change(data)
    manifest.write_text(json.dumps(data), encoding="utf-8")


# --- generate_manifest.py ---------------------------------------------------

def test_generate_lists_every_file_with_sha256_and_size(dist, manifest):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    golden = json.loads((CI / "golden.json").read_text(encoding="utf-8"))
    assert data["manifest_version"] == 1
    assert data["version"] == golden["version"]
    assert data["commit"] == "abc123"
    assert [f["path"] for f in data["files"]] == sorted(p.name for p in dist.iterdir())
    for entry in data["files"]:
        content = (dist / entry["path"]).read_bytes()
        assert entry["sha256"] == hashlib.sha256(content).hexdigest()
        assert entry["size"] == len(content)


def test_generate_fails_on_missing_or_empty_folder(tmp_path):
    assert run("generate_manifest.py", tmp_path / "nope", "--out", tmp_path / "m.json").returncode == 1
    (tmp_path / "empty").mkdir()
    assert run("generate_manifest.py", tmp_path / "empty", "--out", tmp_path / "m.json").returncode == 1


# --- verify_manifest.py: the exit-code matrix -------------------------------

def test_valid_manifest_exits_0(manifest, dist, tmp_path):
    code, data, errors = verify(manifest, dist, tmp_path)
    assert code == 0 and data["ok"] is True and errors == set()
    assert data["files_checked"] == 2


def test_missing_artifact_exits_1(manifest, dist, tmp_path):
    (dist / "pkg-1.0.tar.gz").unlink()
    code, data, errors = verify(manifest, dist, tmp_path)
    assert code == 1 and data["ok"] is False and errors == {"file_missing"}


def test_sha256_mismatch_exits_1(manifest, dist, tmp_path):
    (dist / "pkg-1.0-py3-none-any.whl").write_bytes(b"WHEEL BYTES")  # same size, new bytes
    code, _, errors = verify(manifest, dist, tmp_path)
    assert code == 1 and errors == {"sha256_mismatch"}


def test_size_mismatch_exits_1(manifest, dist, tmp_path):
    edit(manifest, lambda d: d["files"][0].update(size=d["files"][0]["size"] + 1))
    code, _, errors = verify(manifest, dist, tmp_path)
    assert code == 1 and errors == {"size_mismatch"}


@pytest.mark.parametrize("bad", ["../escape.whl", "sub/file.whl", "/abs/file.whl", "C:\\x.whl", ".."])
def test_invalid_path_exits_1(manifest, dist, tmp_path, bad):
    edit(manifest, lambda d: d["files"][0].update(path=bad))
    code, _, errors = verify(manifest, dist, tmp_path)
    assert code == 1 and "invalid_path" in errors


def test_missing_manifest_exits_1(dist, tmp_path):
    code, data, errors = verify(tmp_path / "absent.json", dist, tmp_path)
    assert code == 1 and data["ok"] is False and errors == {"manifest_missing"}


def test_malformed_manifest_exits_1(manifest, dist, tmp_path):
    manifest.write_text("{not json", encoding="utf-8")
    code, _, errors = verify(manifest, dist, tmp_path)
    assert code == 1 and errors == {"manifest_malformed"}


@pytest.mark.parametrize("change", [
    lambda d: d.update(manifest_version=2),
    lambda d: d.pop("version"),
    lambda d: d.update(files=[]),
    lambda d: d["files"][0].update(sha256="xyz"),
    lambda d: d["files"][0].update(size=-1),
    lambda d: d["files"][0].update(extra=True),
])
def test_schema_violation_exits_1(manifest, dist, tmp_path, change):
    edit(manifest, change)
    code, _, errors = verify(manifest, dist, tmp_path)
    assert code == 1 and errors == {"schema_invalid"}


def test_unlisted_file_exits_1(manifest, dist, tmp_path):
    (dist / "stray.txt").write_text("not in the manifest")
    code, _, errors = verify(manifest, dist, tmp_path)
    assert code == 1 and errors == {"unlisted_file"}


def test_duplicate_entry_exits_1(manifest, dist, tmp_path):
    edit(manifest, lambda d: d["files"].append(dict(d["files"][0])))
    code, _, errors = verify(manifest, dist, tmp_path)
    assert code == 1 and errors == {"duplicate_entry"}


def test_version_mismatch_exits_1(manifest, dist, tmp_path):
    code, _, errors = verify(manifest, dist, tmp_path, "--expect-version", "0.0.0")
    assert code == 1 and errors == {"version_mismatch"}


# --- merge_gate.py -----------------------------------------------------------

def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def gate(tmp_path, *reports):
    out = tmp_path / "gate.json"
    result = run("merge_gate.py", *reports, "--out", out)
    return result.returncode, json.loads(out.read_text(encoding="utf-8"))


def test_gate_approves_when_every_report_ok(tmp_path):
    a = write(tmp_path / "a.json", {"ok": True, "errors": []})
    b = write(tmp_path / "b.json", {"ok": True, "errors": []})
    code, data = gate(tmp_path, a, b)
    assert code == 0 and data["approved"] is True


def test_gate_rejects_a_failed_report(tmp_path):
    a = write(tmp_path / "a.json", {"ok": True, "errors": []})
    b = write(tmp_path / "b.json", {"ok": False, "errors": [{"code": "sha256_mismatch"}]})
    code, data = gate(tmp_path, a, b)
    assert code == 1 and data["approved"] is False
    assert "sha256_mismatch" in data["inputs"][1]["reason"]


def test_gate_rejects_a_missing_report(tmp_path):
    a = write(tmp_path / "a.json", {"ok": True, "errors": []})
    code, data = gate(tmp_path, a, tmp_path / "never_written.json")
    assert code == 1 and data["approved"] is False


def test_gate_rejects_malformed_report(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    code, data = gate(tmp_path, bad)
    assert code == 1 and data["approved"] is False


# --- verify_run.py --report --------------------------------------------------

def test_verify_run_writes_a_passing_report(tmp_path):
    pytest.importorskip("cold_fold_engine")
    report = tmp_path / "digest.json"
    result = subprocess.run([sys.executable, str(CI / "verify_run.py"), "--report", str(report)],
                            capture_output=True, text=True)
    data = json.loads(report.read_text(encoding="utf-8"))
    assert result.returncode == 0 and data["ok"] is True and data["errors"] == []

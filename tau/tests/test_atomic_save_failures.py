"""Atomic saving of Apex Engine state: what survives a failed or interrupted save.

Only the save mechanism (temp file in the same folder, flush, fsync,
os.replace, cleanup, best-effort directory fsync) is tested here. The four
execution policies (concurrency, persistence ownership, failure handling,
retries) are still pending Conductor decisions and are not tested as decided.

Failures are injected with the ``inject`` fixture, which patches the standard
library function itself (os.replace, os.fsync, tempfile.mkstemp, os.fdopen),
so these tests do not depend on how tools/apex_engine.py imports it.
"""
import errno
import os

import pytest
from conftest import ENOSPC, T2


def _next_state(apex_module, path):
    """The engine from ``path`` with FLQG2 added: a valid, different state to save."""
    engine = apex_module.ApexEngine.load(path)
    engine.activate("FLQG2", T2)
    return engine


# Success path -------------------------------------------------------------------
def test_save_writes_temp_in_same_folder_fsyncs_then_replaces(apex_module, state_file, inject):
    inject("os.fsync", ENOSPC, when=lambda fd: False)
    inject("os.replace", ENOSPC, when=lambda src, dst: False)
    apex_module.ApexEngine().save(state_file)
    order = [t for t, _ in inject.calls]
    assert order.index("os.fsync") < order.index("os.replace")
    src, dst = next(a for t, a in inject.calls if t == "os.replace")
    assert os.path.dirname(src) == str(state_file.parent) and dst == state_file
    assert os.path.basename(src).startswith(f".{state_file.name}.") and src.endswith(".tmp")


# Failures before the replace: the old file stays byte-for-byte -----------------
FAILURES = [
    pytest.param("tempfile.mkstemp", ENOSPC, OSError, id="temp-create-enospc"),
    pytest.param("tempfile.mkstemp", PermissionError(errno.EACCES, "denied (injected)"), PermissionError,
                 id="temp-create-eacces"),
    pytest.param("os.fdopen", OSError(errno.EMFILE, "too many open files (injected)"), OSError,
                 id="temp-open-fails"),
    pytest.param("os.fsync", ENOSPC, OSError, id="file-fsync-fails"),
    pytest.param("os.replace", ENOSPC, OSError, id="replace-fails"),
    pytest.param("os.replace", KeyboardInterrupt(), KeyboardInterrupt, id="interrupted-at-replace"),
    pytest.param("os.fsync", KeyboardInterrupt(), KeyboardInterrupt, id="interrupted-at-fsync"),
]


@pytest.mark.parametrize("target, exc, raised", FAILURES)
def test_failed_save_keeps_old_file_and_leaves_no_temp(apex_module, existing_state_file, inject,
                                                       dir_snapshot, target, exc, raised):
    folder = existing_state_file.parent
    before = dir_snapshot(folder)
    engine = _next_state(apex_module, existing_state_file)
    inject(target, exc)
    with pytest.raises(raised):
        engine.save(existing_state_file)
    assert dir_snapshot(folder) == before          # same files, same bytes, no *.tmp
    assert [r["stage"] for r in apex_module.ApexEngine.load(existing_state_file).activated] == ["FLQG1"]


def test_failed_save_into_new_file_creates_nothing(apex_module, state_file, inject):
    inject("os.replace", ENOSPC)
    with pytest.raises(OSError):
        apex_module.ApexEngine().save(state_file)
    assert list(state_file.parent.iterdir()) == []


def test_temp_descriptor_is_closed_when_fdopen_fails(apex_module, state_file, monkeypatch):
    import tempfile
    opened = []
    real_mkstemp = tempfile.mkstemp

    def mkstemp(*a, **k):
        fd, name = real_mkstemp(*a, **k)
        opened.append(fd)
        return fd, name

    def fdopen(*a, **k):
        raise OSError(errno.EMFILE, "too many open files (injected)")

    monkeypatch.setattr(tempfile, "mkstemp", mkstemp)
    monkeypatch.setattr(os, "fdopen", fdopen)
    with pytest.raises(OSError):
        apex_module.ApexEngine().save(state_file)
    with pytest.raises(OSError):
        os.fstat(opened[0])                       # descriptor was closed, not leaked
    assert list(state_file.parent.iterdir()) == []


def test_missing_parent_folder_fails_without_creating_it(apex_module, tmp_path):
    target = tmp_path / "missing" / "apex_state.json"
    with pytest.raises(FileNotFoundError):
        apex_module.ApexEngine().save(target)
    assert not (tmp_path / "missing").exists()


@pytest.mark.skipif(os.name != "posix" or os.geteuid() == 0,
                    reason="needs POSIX permissions and a non-root user")
def test_read_only_folder_keeps_old_file(apex_module, existing_state_file, dir_snapshot):
    folder = existing_state_file.parent
    before = dir_snapshot(folder)
    engine = _next_state(apex_module, existing_state_file)
    folder.chmod(0o500)
    try:
        with pytest.raises(PermissionError):
            engine.save(existing_state_file)
    finally:
        folder.chmod(0o700)
    assert dir_snapshot(folder) == before


# CLI: a temp-file creation failure is reported, not raised ----------------------
def test_cli_reports_temp_file_creation_failure(apex_module, existing_state_file, inject,
                                                dir_snapshot, capsys):
    before = dir_snapshot(existing_state_file.parent)
    inject("tempfile.mkstemp", ENOSPC)
    assert apex_module.main(["--activate", "FLQG2", "--state", str(existing_state_file)]) == 2
    err = capsys.readouterr().err
    assert "cannot use state file" in err and "No space left" in err and "Traceback" not in err
    assert dir_snapshot(existing_state_file.parent) == before


# Directory fsync: found by descriptor, best effort, POSIX only ------------------
def test_directory_is_fsynced_after_replace(apex_module, state_file, dir_fsync_probe):
    apex_module.ApexEngine().save(state_file)
    assert len(dir_fsync_probe.dir_fsyncs) == 1
    assert len(dir_fsync_probe.file_fsyncs) == 1
    assert dir_fsync_probe.dir_fds == set()           # the directory descriptor was closed


def test_directory_fsync_failure_keeps_the_new_file(apex_module, existing_state_file, dir_fsync_probe):
    dir_fsync_probe.fail_with = OSError(errno.EIO, "I/O error (injected)")
    engine = _next_state(apex_module, existing_state_file)
    engine.save(existing_state_file)                  # does not raise: best effort
    assert dir_fsync_probe.dir_fsyncs and dir_fsync_probe.file_fsyncs
    assert dir_fsync_probe.dir_fds == set()
    stages = [r["stage"] for r in apex_module.ApexEngine.load(existing_state_file).activated]
    assert stages == ["FLQG1", "FLQG2"]
    assert [p.name for p in existing_state_file.parent.iterdir()] == [existing_state_file.name]


def test_directory_open_failure_is_ignored(apex_module, state_file, inject):
    inject("os.open", PermissionError(errno.EACCES, "denied (injected)"),
           when=lambda path, *a, **k: os.path.isdir(path))
    apex_module.ApexEngine().save(state_file)
    assert state_file.exists()

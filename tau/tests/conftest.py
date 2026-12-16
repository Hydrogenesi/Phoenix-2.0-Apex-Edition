import errno
import importlib
import importlib.util
import json
import os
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


# Apex Engine state files: shared fixtures and failure injection ----------------
APEX_ENGINE_PATH = TAU.parent / "tools" / "apex_engine.py"
T1 = "2026-12-15T10:00:00+00:00"
T2 = "2026-12-15T10:05:00+00:00"


@pytest.fixture(scope="session")
def apex_module():
    """tools/apex_engine.py, loaded once (it is a script, not a package)."""
    spec = importlib.util.spec_from_file_location("apex_engine_fixture", APEX_ENGINE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def state_file(tmp_path):
    """An isolated state-file path in its own empty folder."""
    return tmp_path / "apex_state.json"


@pytest.fixture
def existing_state_file(apex_module, state_file):
    """A state file written by the real ApexEngine (FLQG1 active), so its format is the real one."""
    engine = apex_module.ApexEngine()
    engine.activate("FLQG1", T1)
    engine.save(state_file)
    return state_file


@pytest.fixture
def dir_snapshot():
    """Every file in a folder with its bytes; equal snapshots = nothing added, removed or changed."""
    def take(folder):
        return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}
    return take


@pytest.fixture
def inject(monkeypatch):
    """Make a standard-library call fail, whichever module calls it.

    ``inject("os.replace", OSError(...))`` patches the function on the module that
    defines it (``os``, ``tempfile``), not on the module under test, so the same
    fixture works for any code that saves files. ``when`` limits the failure to
    calls whose arguments match; ``calls`` records every call. monkeypatch undoes
    the patch at the end of the test.
    """
    calls: list[tuple[str, tuple]] = []

    def install(target: str, exc: BaseException, when=None):
        mod_name, attr = target.rsplit(".", 1)
        mod = importlib.import_module(mod_name)
        real = getattr(mod, attr)

        def wrapper(*args, **kwargs):
            calls.append((target, args))
            if when is None or when(*args, **kwargs):
                raise exc
            return real(*args, **kwargs)

        monkeypatch.setattr(mod, attr, wrapper)
        return wrapper

    install.calls = calls
    return install


class DirFsyncProbe:
    """Tells directory fsyncs apart from file fsyncs by the descriptor, not by call order.

    It records every descriptor ``os.open`` returns for a directory, and every
    ``os.fsync`` on such a descriptor. Set ``fail_with`` to make only directory
    fsyncs fail.
    """

    def __init__(self, monkeypatch):
        self.dir_fds: set[int] = set()
        self.dir_fsyncs: list[int] = []
        self.file_fsyncs: list[int] = []
        self.fail_with: BaseException | None = None
        real_open, real_fsync, real_close = os.open, os.fsync, os.close

        def open_(path, flags, *args, **kwargs):
            fd = real_open(path, flags, *args, **kwargs)
            if os.path.isdir(path):
                self.dir_fds.add(fd)
            return fd

        def fsync(fd):
            if fd in self.dir_fds:
                self.dir_fsyncs.append(fd)
                if self.fail_with is not None:
                    raise self.fail_with
            else:
                self.file_fsyncs.append(fd)
            return real_fsync(fd)

        def close(fd):
            self.dir_fds.discard(fd)
            return real_close(fd)

        monkeypatch.setattr(os, "open", open_)
        monkeypatch.setattr(os, "fsync", fsync)
        monkeypatch.setattr(os, "close", close)


@pytest.fixture
def dir_fsync_probe(monkeypatch):
    if os.name != "posix":
        pytest.skip("directory fsync is POSIX only")
    return DirFsyncProbe(monkeypatch)


ENOSPC = OSError(errno.ENOSPC, "No space left on device (injected)")

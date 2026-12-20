import subprocess
import sys

from apex.commands._scripts import CODE_DIR


def test_code_dir_holds_the_scripts():
    assert (CODE_DIR / "apex_atlas.py").is_file()


def test_cli_help_lists_commands():
    out = subprocess.run([sys.executable, "-m", "apex", "--help"], capture_output=True,
                         text=True, cwd=CODE_DIR, check=True).stdout
    for cmd in ("atlas-build", "atlas-bundle", "atlas-release", "atlas-clean", "atlas-verify"):
        assert cmd in out

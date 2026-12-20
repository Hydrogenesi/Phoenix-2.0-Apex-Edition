"""Helpers shared by the apex commands.

The Atlas scripts sit beside the apex package (atum/code/). They import each
other by plain module name, call each other as ``python3 <script>.py`` and
read and write their outputs relative to the current directory, so every
command runs from that folder, wherever ``apex`` is called from.
"""

import os
import subprocess
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[2]


def enter_code_dir() -> None:
    os.chdir(CODE_DIR)


def run_script(name: str) -> None:
    script = CODE_DIR / name
    if not script.is_file():
        raise SystemExit(f"[Apex] {name} not found in {CODE_DIR}")
    subprocess.run([sys.executable, str(script)], check=True, cwd=CODE_DIR)

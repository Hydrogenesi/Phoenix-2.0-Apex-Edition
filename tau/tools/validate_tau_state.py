#!/usr/bin/env python3
"""Same command as the original validate_tau_state.py.

Usage: python tools/validate_tau_state.py STATE.json [--context nominal|routing|always|all]
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from tau_runtime.validator import main  # noqa: E402

sys.exit(main())

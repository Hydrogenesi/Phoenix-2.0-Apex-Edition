"""``python -m tau_runtime STATE.json [--context ...]`` validates a TAU state."""
import sys

from .validator import main

sys.exit(main())

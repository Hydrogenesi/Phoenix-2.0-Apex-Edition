"""HA_8.1_ Dragon Engine, packaged for Phoenix 2.0 Apex Edition.

The engine itself is ``ha_8_1_dragon.py``, kept byte-for-byte as the
Conductor's sealed file (1 March 2026). This module only re-exports it, so
the sealed file never needs editing to be imported.
"""

from importlib.metadata import PackageNotFoundError, version as _version

from .ha_8_1_dragon import (  # noqa: F401  (re-exported API)
    DEG_OPERATION,
    DEG_TOTAL,
    DEG_TOTALITY,
    G0,
    L0,
    Ma,
    N,
    R_MAX_EXP,
    SPLITS,
    force_dark,
    force_electroweak,
    force_gravity,
    force_strong,
    law_energy,
    law_knot,
    law_mach,
    law_period,
    law_pinch,
    law_radius,
    law_tension,
    law_velocity,
    print_state,
    run,
    seed_mode,
    sigil_state,
    vessel_state,
)
from .digest import trace, trace_digest  # noqa: F401

try:
    __version__ = _version("dragon-engine")
except PackageNotFoundError:  # running from a source checkout
    __version__ = "0+unknown"

"""TAU runtime: state model, command dispatcher, diagnostics and persistence
for the TAU Engine (◎ 8800, ▲ 7100, ∞ 8100, ◯ 8900), built on the v1.1.0 schemas."""
from .cold_fold import ColdFoldRoot
from .dispatcher import FAILED, SUCCESS, TauRuntime, diagnose
from .persistence import load, save
from .spec import COMMAND_FLOW, OFF_FLOW, load_spec
from .state import LAYERS, TauState
from .validator import document_errors, validate

__version__ = "0.1.0"
__all__ = ["ColdFoldRoot", "TauRuntime", "diagnose", "TauState", "SUCCESS", "FAILED", "LAYERS",
           "COMMAND_FLOW", "OFF_FLOW", "load_spec", "validate", "document_errors", "save", "load"]

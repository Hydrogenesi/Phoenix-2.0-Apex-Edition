"""AMC (Apex Master Class): the knot that binds QPE, the Einstein Engine and TAU.

The binding is read from ``binding.yaml``, a template whose status is
``proposed`` until the Conductor accepts it.
"""
from .knot import BLOCKED, AMCKnot, TemplateError, load_template

__all__ = ["BLOCKED", "AMCKnot", "TemplateError", "load_template"]
__version__ = "0.1.0"

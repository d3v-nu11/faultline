"""Compatibility alias; implementation lives in faultline.cli."""
import sys
from faultline import cli as _implementation

sys.modules[__name__] = _implementation

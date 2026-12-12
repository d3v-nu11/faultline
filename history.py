"""Compatibility alias; implementation lives in faultline.history."""
import sys
from faultline import history as _implementation

sys.modules[__name__] = _implementation

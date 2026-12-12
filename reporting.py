"""Compatibility alias; implementation lives in faultline.reporting."""
import sys
from faultline import reporting as _implementation

sys.modules[__name__] = _implementation

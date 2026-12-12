"""Compatibility alias; implementation lives in faultline.adapters."""
import sys
from faultline import adapters as _implementation

sys.modules[__name__] = _implementation

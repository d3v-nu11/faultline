"""Compatibility alias; implementation lives in faultline.comparison."""
import sys
from faultline import comparison as _implementation

sys.modules[__name__] = _implementation

"""Compatibility alias; implementation lives in faultline.performance."""
import sys
from faultline import performance as _implementation

sys.modules[__name__] = _implementation

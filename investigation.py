"""Compatibility alias; implementation lives in faultline.investigation."""
import sys
from faultline import investigation as _implementation

sys.modules[__name__] = _implementation

"""Compatibility alias; implementation lives in faultline.subnet."""
import sys
from faultline import subnet as _implementation

sys.modules[__name__] = _implementation

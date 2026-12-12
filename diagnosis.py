"""Compatibility alias; implementation lives in faultline.diagnosis."""
import sys
from faultline import diagnosis as _implementation

sys.modules[__name__] = _implementation

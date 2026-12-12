"""Compatibility alias; implementation lives in faultline.advanced_diagnosis."""
import sys
from faultline import advanced_diagnosis as _implementation

sys.modules[__name__] = _implementation

"""Compatibility alias; implementation lives in faultline.configuration."""
import sys
from faultline import configuration as _implementation

sys.modules[__name__] = _implementation

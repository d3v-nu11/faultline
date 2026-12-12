"""Compatibility alias; implementation lives in faultline.system_info."""
import sys
from faultline import system_info as _implementation

sys.modules[__name__] = _implementation

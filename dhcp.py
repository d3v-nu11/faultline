"""Compatibility alias; implementation lives in faultline.dhcp."""
import sys
from faultline import dhcp as _implementation

sys.modules[__name__] = _implementation

"""Compatibility alias; implementation lives in faultline.network."""
import sys
from faultline import network as _implementation

sys.modules[__name__] = _implementation

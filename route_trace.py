"""Compatibility alias; implementation lives in faultline.route_trace."""
import sys
from faultline import route_trace as _implementation

sys.modules[__name__] = _implementation

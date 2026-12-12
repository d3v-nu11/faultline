"""Compatibility alias; implementation lives in faultline.linux_route."""
import sys
from faultline import linux_route as _implementation

sys.modules[__name__] = _implementation

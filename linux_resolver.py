"""Compatibility alias; implementation lives in faultline.linux_resolver."""
import sys
from faultline import linux_resolver as _implementation

sys.modules[__name__] = _implementation

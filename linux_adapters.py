"""Compatibility alias; implementation lives in faultline.linux_adapters."""
import sys
from faultline import linux_adapters as _implementation

sys.modules[__name__] = _implementation

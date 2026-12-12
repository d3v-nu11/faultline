"""Compatibility alias; implementation lives in faultline.linux_performance."""
import sys
from faultline import linux_performance as _implementation

sys.modules[__name__] = _implementation

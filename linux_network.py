"""Compatibility alias; implementation lives in faultline.linux_network."""
import sys
from faultline import linux_network as _implementation

sys.modules[__name__] = _implementation

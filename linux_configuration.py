"""Compatibility alias; implementation lives in faultline.linux_configuration."""
import sys
from faultline import linux_configuration as _implementation

sys.modules[__name__] = _implementation

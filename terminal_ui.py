"""Compatibility alias; implementation lives in faultline.terminal_ui."""
import sys
from faultline import terminal_ui as _implementation

sys.modules[__name__] = _implementation

"""Compatibility alias; implementation lives in faultline.report_commands."""
import sys
from faultline import report_commands as _implementation

sys.modules[__name__] = _implementation

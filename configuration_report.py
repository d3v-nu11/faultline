"""Compatibility alias; implementation lives in faultline.configuration_report."""
import sys
from faultline import configuration_report as _implementation

sys.modules[__name__] = _implementation

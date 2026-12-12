"""Compatibility alias; implementation lives in faultline.privacy."""
import sys
from faultline import privacy as _implementation

sys.modules[__name__] = _implementation

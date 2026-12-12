"""Compatibility entry point for running Faultline from source."""
import sys
from faultline import main as _implementation

if __name__ == "__main__":
    raise SystemExit(_implementation.main())
else:
    sys.modules[__name__] = _implementation

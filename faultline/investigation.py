from datetime import datetime, timezone
from uuid import uuid4
from copy import deepcopy

from .cli import VERSION


SCHEMA_VERSION = 1


def generate_investigation_id():
    date = datetime.now(timezone.utc).strftime("%Y%m%d")
    identifier = uuid4().hex

    return f"FL-{date}-{identifier.upper()}"


def create_investigation(
    mode,
    system=None,
    configuration=None,
    connectivity=None,
    performance=None,
    route=None,
    diagnosis=None
):
    record = {
        "schema_version": SCHEMA_VERSION,
        "investigation_id": generate_investigation_id(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "faultline_version": VERSION,
        "mode": mode,
        "system": system,
        "configuration": configuration,
        "connectivity": connectivity,
        "performance": performance,
        "route": route,
        "diagnosis": diagnosis
    }

    return deepcopy(record)
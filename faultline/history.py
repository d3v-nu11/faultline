from pathlib import Path
from datetime import datetime

from .reporting import (
    get_report_directory,
    load_json_report,
    validate_investigation_id
)


def get_timestamp(record):
    timestamp = datetime.fromisoformat(record["created_at"])

    if timestamp.utcoffset() is None:
        raise ValueError("Report timestamp has no timezone.")

    return timestamp


def list_investigations(directory=None):
    if directory is None:
        directory = get_report_directory()

    directory = Path(directory)

    records = []
    errors = []

    if not directory.exists():
        return records, errors

    for path in directory.glob("*.json"):

        try:
            record = load_json_report(path)

            if path.stem != record["investigation_id"]:
                raise ValueError("Filename and investigation ID differ.")

            get_timestamp(record)

            records.append(record)

        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append({
                "file": path.name,
                "error": str(error)
            })

    records.sort(
        key=lambda record: (
            get_timestamp(record),
            record["investigation_id"]
        ),
        reverse=True
    )

    return records, errors


def get_investigation(identifier, directory=None):
    if not validate_investigation_id(identifier):
        raise ValueError("Invalid investigation ID.")

    if directory is None:
        directory = get_report_directory()

    path = Path(directory) / f"{identifier}.json"

    record = load_json_report(path)

    if record["investigation_id"] != identifier:
        raise ValueError("Investigation ID mismatch.")

    get_timestamp(record)

    return record


def summarise_investigation(record):
    diagnosis = record.get("diagnosis") or {}

    return {
        "id": record["investigation_id"],
        "created": record["created_at"],
        "mode": record["mode"],
        "version": record["faultline_version"],
        "classification": diagnosis.get(
            "classification", "No assessment available"
        ),
        "privacy_mode": record.get("privacy_mode", False)
    }
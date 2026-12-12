import os
import json
import re
import math
import tempfile
import stat
from datetime import datetime
from pathlib import Path
from html import escape


def _source_root():
    root = Path(__file__).resolve().parents[1]
    if (root / "pyproject.toml").is_file() and (root / "tools" / "build_portable.py").is_file():
        return root
    return None


REPORT_DIRECTORY = (_source_root() / "reports" if _source_root() is not None
                    else Path.home() / ".faultline" / "reports")


def get_report_directory():
    """Source checkouts retain reports; installed and portable builds use home."""
    override = os.environ.get("FAULTLINE_REPORT_DIR")
    if override:
        return Path(override).expanduser().resolve()
    source = _source_root()
    if source is not None:
        return source / "reports"
    return Path.home() / ".faultline" / "reports"


def validate_investigation_id(identifier):
    if not isinstance(identifier, str):
        return False

    return re.fullmatch(
        r"FL-\d{8}-[A-F0-9]{32}",
        identifier
    ) is not None


MAX_REPORT_BYTES = 4 * 1024 * 1024
MAX_REPORT_DEPTH = 32


def _publish_report(path, content):
    """Write completely before publishing, without replacing existing files."""
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n",
            prefix=".faultline-", suffix=".tmp",
            dir=path.parent, delete=False
        ) as file:
            temp_path = Path(file.name)
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        # Same-directory hard link: fails if the final name already exists.
        # Do not fall back to a potentially destructive replacement.
        os.link(temp_path, path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    return path


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field in report.")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("Non-finite JSON number in report.")


def _validate_values(value, depth=0):
    if depth > MAX_REPORT_DEPTH:
        raise ValueError("Report nesting exceeds the supported limit.")
    if isinstance(value, dict):
        for key, item in value.items():
            _validate_values(key, depth + 1)
            _validate_values(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _validate_values(item, depth + 1)
    elif isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Non-finite number in report.")
    elif isinstance(value, str):
        if any((ord(ch) < 32 and ch not in "\n\t") or
               127 <= ord(ch) <= 159 or 0xD800 <= ord(ch) <= 0xDFFF
               for ch in value):
            raise ValueError("Unsupported control character in report.")


def _validate_record(record):
    if not isinstance(record, dict):
        raise ValueError("Invalid investigation record.")
    if type(record.get("schema_version")) is not int or record["schema_version"] != 1:
        raise ValueError("Unsupported report schema version.")
    if not validate_investigation_id(record.get("investigation_id")):
        raise ValueError("Invalid investigation ID.")
    timestamp = record.get("created_at")
    if not isinstance(timestamp, str) or datetime.fromisoformat(timestamp).utcoffset() is None:
        raise ValueError("Invalid or timezone-less report timestamp.")
    version = record.get("faultline_version")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("Invalid report version.")
    if record.get("mode") not in ("quick", "full", "performance", "route", "config"):
        raise ValueError("Invalid diagnostic mode.")
    if "privacy_mode" in record and type(record["privacy_mode"]) is not bool:
        raise ValueError("Invalid privacy marker.")
    for section in ("system", "configuration", "connectivity", "performance", "route", "diagnosis"):
        if record.get(section) is not None and not isinstance(record[section], dict):
            raise ValueError(f"Invalid {section} section.")
    for result in (record.get("performance") or {}).values():
        if result is not None and not isinstance(result, dict):
            raise ValueError("Invalid performance measurement.")
    diagnosis = record.get("diagnosis") or {}
    for key in ("classification", "confidence"):
        if diagnosis.get(key) is not None and not isinstance(diagnosis[key], str):
            raise ValueError(f"Invalid diagnosis {key}.")
    if diagnosis.get("evidence") is not None and not isinstance(diagnosis["evidence"], list):
        raise ValueError("Invalid diagnosis evidence.")
    _validate_values(record)


def save_json_report(record, directory=None):
    identifier = record.get("investigation_id")

    if not validate_investigation_id(identifier):
        raise ValueError("Invalid investigation ID.")

    if directory is None:
        directory = get_report_directory()

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    path = directory / f"{identifier}.json"

    content = json.dumps(
        record,
        indent=4,
        ensure_ascii=False,
        allow_nan=False
    )

    if len(content.encode("utf-8")) > MAX_REPORT_BYTES:
        raise ValueError("Report exceeds the supported size limit.")
    return _publish_report(path, content)


def load_json_report(path):
    path = Path(path)
    # Reject links, directories and special files before attempting a read.
    # This is not a race-proof sandbox; use a directory you control.
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Report must be a regular file, not a link or special file.")
    with path.open("rb") as file:
        raw = file.read(MAX_REPORT_BYTES + 1)
    if len(raw) > MAX_REPORT_BYTES:
        raise ValueError("Report exceeds the supported size limit.")
    try:
        record = json.loads(raw.decode("utf-8"),
                            object_pairs_hook=_unique_object,
                            parse_constant=_reject_constant)
        _validate_record(record)
    except RecursionError as error:
        raise ValueError("Report nesting exceeds the supported limit.") from error
    return record


def generate_text_report(record):
    lines = [
        "=" * 65,
        "FAULTLINE - NETWORK INVESTIGATION REPORT",
        "=" * 65,
        "",
        f"Investigation ID: {record['investigation_id']}",
        f"Created: {record['created_at']}",
        f"Faultline version: {record['faultline_version']}",
        f"Diagnostic mode: {record['mode'].upper()}",
        f"Privacy mode: {'Enabled' if record.get('privacy_mode') else 'Disabled'}",
        ""
    ]

    sections = {
        "SYSTEM INFORMATION": "system",
        "NETWORK CONFIGURATION": "configuration",
        "CONNECTIVITY": "connectivity",
        "NETWORK PERFORMANCE": "performance",
        "ROUTING": "route",
        "DIAGNOSTIC ASSESSMENT": "diagnosis"
    }

    def format_section(data, indent=0):
        prefix = " " * indent

        if isinstance(data, dict):
            for key, value in data.items():
                label = key.replace("_", " ").capitalize()

                if isinstance(value, (dict, list)):
                    lines.append(f"{prefix}{label}:")
                    format_section(value, indent + 4)
                else:
                    display = "Unavailable" if value is None else value
                    lines.append(f"{prefix}{label}: {display}")

        elif isinstance(data, list):
            if not data:
                lines.append(f"{prefix}None recorded")

            for item in data:
                if isinstance(item, (dict, list)):
                    lines.append(f"{prefix}-")
                    format_section(item, indent + 4)
                else:
                    lines.append(f"{prefix}- {item}")

        else:
            display = "Unavailable" if data is None else data
            lines.append(f"{prefix}{display}")

    for title, key in sections.items():
        lines.append("-" * 65)
        lines.append(title)
        lines.append("-" * 65)

        data = record.get(key)

        if data is None:
            lines.append("No data collected.")
        else:
            format_section(data)

        lines.append("")

    lines.extend([
        "=" * 65,
        "END OF INVESTIGATION REPORT",
        "=" * 65
    ])

    return "\n".join(lines) + "\n"


def save_text_report(record, directory=None):
    identifier = record.get("investigation_id")

    if not validate_investigation_id(identifier):
        raise ValueError("Invalid investigation ID.")

    if directory is None:
        directory = get_report_directory()

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    path = directory / f"{identifier}.txt"

    content = generate_text_report(record)

    return _publish_report(path, content)

def generate_html_report(record):

    def safe(value):
        if value is None:
            return "N/A"

        return escape(str(value), quote=True)

    diagnosis = record.get("diagnosis") or {}

    classification = diagnosis.get(
        "classification", "No assessment available"
    )

    confidence = diagnosis.get(
        "confidence", "Unavailable"
    )

    if classification == "No faults detected":
        status = "success"
    elif classification in (
        "Inconclusive", "No assessment available"
    ):
        status = "neutral"
    else:
        status = "warning"

    performance = record.get("performance") or {}

    rows = []

    for name, result in performance.items():

        if result is None:
            rows.append(
                f"<tr><td>{safe(name)}</td>"
                '<td colspan="7">Unavailable</td></tr>'
            )
            continue

        rows.append(
            "<tr>"
            f"<td>{safe(name)}</td>"
            f"<td>{safe(result.get('target'))}</td>"
            f"<td>{safe(result.get('received'))}/"
            f"{safe(result.get('sent'))}</td>"
            f"<td>{safe(result.get('packet_loss'))}</td>"
            f"<td>{safe(result.get('average'))}</td>"
            f"<td>{safe(result.get('minimum'))}</td>"
            f"<td>{safe(result.get('maximum'))}</td>"
            f"<td>{safe(result.get('jitter'))}</td>"
            "</tr>"
        )

    if not rows:
        rows.append(
            '<tr><td colspan="8">'
            'No performance data collected.'
            '</td></tr>'
        )

    evidence = diagnosis.get("evidence") or []

    evidence_html = "".join(
        f"<li>{safe(item)}</li>"
        for item in evidence
    )

    if not evidence_html:
        evidence_html = "<li>No supporting evidence recorded.</li>"

    stylesheet = """
        * {
            box-sizing: border-box;
        }

        body {
            background: #0d1117;
            color: #e6edf3;
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 32px;
            line-height: 1.6;
        }

        main {
            max-width: 1100px;
            margin: auto;
        }

        header {
            border-bottom: 1px solid #30363d;
            padding-bottom: 20px;
            margin-bottom: 24px;
        }

        h1 {
            color: #62dfa0;
            letter-spacing: 6px;
            margin: 0;
            font-size: 38px;
        }

        h2 {
            font-size: 18px;
            margin-top: 0;
        }

        .muted {
            color: #8b949e;
        }

        .card {
            background: #161b22;
            border: 1px solid #30363d;
            border-radius: 10px;
            padding: 24px;
            margin-bottom: 20px;
            overflow-x: auto;
        }

        .success {
            color: #62dfa0;
        }

        .warning {
            color: #e3b341;
        }

        .neutral {
            color: #8b949e;
        }

        .classification {
            font-size: 26px;
            font-weight: bold;
        }

        table {
            border-collapse: collapse;
            width: 100%;
            font-size: 14px;
        }

        th, td {
            text-align: left;
            padding: 12px;
            border-bottom: 1px solid #30363d;
        }

        th {
            color: #8b949e;
        }

        pre {
            white-space: pre-wrap;
            overflow-wrap: anywhere;
            font-size: 13px;
            color: #b1bac4;
        }

        summary {
            cursor: pointer;
            font-weight: bold;
        }

        footer {
            color: #8b949e;
            text-align: center;
            font-size: 12px;
            padding: 20px;
        }

        @media print {
            body, .card {
                background: white;
                color: black;
            }

            pre, .muted, th {
                color: #333;
            }
        }
    """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">
    <meta http-equiv="Content-Security-Policy"
          content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
    <meta name="referrer" content="no-referrer">
    <title>Faultline Investigation Report</title>
    <style>{stylesheet}</style>
</head>
<body>
<main>

    <header>
        <h1>FAULTLINE</h1>
        <div class="muted">
            NETWORK INVESTIGATION REPORT
        </div>
    </header>

    <section class="card">
        <h2>Investigation information</h2>
        <div>ID: {safe(record.get('investigation_id'))}</div>
        <div>Created: {safe(record.get('created_at'))}</div>
        <div>Version: {safe(record.get('faultline_version'))}</div>
        <div>Mode: {safe(record.get('mode'))}</div>
        <div>Privacy mode: {'Enabled' if record.get('privacy_mode') else 'Disabled'}</div>
    </section>

    <section class="card">
        <h2>Diagnostic assessment</h2>

        <div class="classification {status}">
            {safe(classification)}
        </div>

        <p class="muted">
            Confidence: {safe(confidence)}
        </p>
    </section>

    <section class="card">
        <h2>Network performance</h2>

        <table>
            <thead>
                <tr>
                    <th>Destination</th>
                    <th>Target IP</th>
                    <th>Replies</th>
                    <th>Loss (%)</th>
                    <th>Avg</th>
                    <th>Min</th>
                    <th>Max</th>
                    <th>Jitter</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows)}
            </tbody>
        </table>

        <p class="muted">
            Latency and jitter measured in milliseconds.
        </p>
    </section>

    <section class="card">
        <h2>Supporting evidence</h2>
        <ul>{evidence_html}</ul>
    </section>

    <section class="card">
        <details>
            <summary>Complete investigation details</summary>
            <pre>{safe(generate_text_report(record))}</pre>
        </details>
    </section>

    <footer>
        FAULTLINE | Evidence-based network diagnostics
    </footer>

</main>
</body>
</html>
"""


def save_html_report(record, directory=None):
    identifier = record.get("investigation_id")

    if not validate_investigation_id(identifier):
        raise ValueError("Invalid investigation ID.")

    if directory is None:
        directory = get_report_directory()

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    path = directory / f"{identifier}.html"

    content = generate_html_report(record)

    return _publish_report(path, content)
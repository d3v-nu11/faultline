from .investigation import create_investigation
from .privacy import create_private_report
from .history import (
    list_investigations,
    get_investigation,
    summarise_investigation
)
from .reporting import (
    save_json_report,
    save_text_report,
    save_html_report,
    generate_text_report
)
from .comparison import compare_investigations
from .terminal_ui import print_section, safe_terminal_text


def save_investigation(args, **data):
    record = create_investigation(args.mode, **data)

    if args.private:
        record = create_private_report(record)

    print_section("INVESTIGATION REPORT")

    print("Investigation ID:", record["investigation_id"])
    print("Privacy mode:", args.private)

    print("JSON report:", safe_terminal_text(save_json_report(record)))

    if args.export in ("text", "all"):
        print("Text report:", safe_terminal_text(save_text_report(record)))

    if args.export in ("html", "all"):
        print("HTML report:", safe_terminal_text(save_html_report(record)))

    return record


def display_history():
    print_section("INVESTIGATION HISTORY")

    records, errors = list_investigations()

    print("Investigations found:", len(records))

    for record in records:
        try:
            summary = summarise_investigation(record)
        except (KeyError, TypeError, AttributeError):
            print("\nSkipping malformed investigation.")
            continue

        print()
        print("ID:", safe_terminal_text(summary["id"]))
        print("Created:", safe_terminal_text(summary["created"]))
        print("Mode:", safe_terminal_text(summary["mode"]))
        print("Classification:", safe_terminal_text(summary["classification"]))
        print("Privacy mode:", safe_terminal_text(summary["privacy_mode"]))

    for error in errors:
        print("\nSkipped:", safe_terminal_text(error["file"]))
        print("Reason:", safe_terminal_text(error["error"]))


def display_investigation(identifier):
    record = get_investigation(identifier)

    print(safe_terminal_text(generate_text_report(record), multiline=True))


def display_comparison(previous_id, current_id):
    previous = get_investigation(previous_id)
    current = get_investigation(current_id)

    result = compare_investigations(previous, current)

    print_section("INVESTIGATION COMPARISON")

    print("Previous:", previous_id)
    print("Current:", current_id)

    sections = {
        "Configuration": "configuration_changes",
        "Connectivity": "connectivity_changes",
        "Diagnosis": "diagnosis_changes"
    }

    for title, key in sections.items():
        print_section(title)

        if not result[key]:
            print("No differences found among available comparable fields.")
            continue

        for change in result[key]:
            print(
                f"{safe_terminal_text(change['field'])}: "
                f"{safe_terminal_text(change['previous'])} -> "
                f"{safe_terminal_text(change['current'])}"
            )

    print_section("PERFORMANCE CHANGES")

    if not result["performance_changes"]:
        print("No comparable measurement changes recorded.")

    for change in result["performance_changes"]:
        print(
            f"{safe_terminal_text(change['destination'])} | "
            f"{change['metric']}: "
            f"{safe_terminal_text(change['previous'])} -> "
            f"{change['current']} "
            f"({change['difference']:+g} "
            f"{change['unit']})"
        )

    if result["limitations"]:
        print_section("COMPARISON LIMITATIONS")

        for limitation in result["limitations"]:
            print("  -", safe_terminal_text(limitation))
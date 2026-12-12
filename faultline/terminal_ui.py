import os
import sys
import unicodedata


COLORS = {
    "green": "\033[92m",
    "red": "\033[91m",
    "yellow": "\033[93m",
    "cyan": "\033[96m",
    "grey": "\033[90m",
    "bold": "\033[1m",
    "reset": "\033[0m"
}

color_enabled = False


def safe_terminal_text(value, *, multiline=False):
    """Render untrusted text without terminal controls or hidden formatting."""
    result = []
    for char in str(value):
        if multiline and char in "\n\t":
            result.append(char)
        elif unicodedata.category(char) in ("Cc", "Cf", "Cs", "Zl", "Zp"):
            result.append(ascii(char)[1:-1])
        else:
            result.append(char)
    return "".join(result)


def configure_color(no_color=False):
    global color_enabled

    color_enabled = (
        not no_color
        and sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
        and os.environ.get("TERM") != "dumb"
    )


def color(text, style):
    if not color_enabled:
        return str(text)

    return (
        COLORS.get(style, "")
        + str(text)
        + COLORS["reset"]
    )


def print_banner(version, mode):
    print()
    print(color("F A U L T L I N E", "green"))
    print(color("NETWORK DIAGNOSTIC UTILITY", "grey"))
    print(color(f"Version {version} | Mode: {mode.upper()}", "grey"))
    print(color("-" * 60, "grey"))


def print_section(title):
    print()
    print(color("-" * 60, "grey"))
    print(color(title.upper(), "cyan"))
    print(color("-" * 60, "grey"))


def print_status(label, status):
    if status is True:
        indicator = color("[ PASS ]", "green")

    elif status is False:
        indicator = color("[ FAIL ]", "red")

    else:
        indicator = color("[ WARN ]", "yellow")

    print(f"  {indicator} {label}")

def format_measurement(value, decimals=1):
    if value is None:
        return "N/A"

    return f"{value:.{decimals}f}"


def print_performance_table(results):
    header = (
        f"{'Destination':<12}"
        f"{'Target IP':<16}"
        f"{'Replies':>8}"
        f"{'Loss':>8}"
        f"{'Avg':>7}"
        f"{'Min':>7}"
        f"{'Max':>7}"
        f"{'Jitter':>8}"
    )

    width = len(header)

    print()
    print(color(header, "cyan"))
    print(color("-" * width, "grey"))

    for name, result in results.items():

        if result is None:
            print(
                f"{name:<12}"
                + color("Measurement unavailable", "yellow")
            )
            continue

        replies = f'{result["received"]}/{result["sent"]}'
        loss = result["packet_loss"]

        if loss == 0:
            loss_color = "green"
        elif loss == 100:
            loss_color = "red"
        else:
            loss_color = "yellow"

        loss_text = f"{loss:.1f}%"

        average = format_measurement(result["average"])
        minimum = format_measurement(result["minimum"])
        maximum = format_measurement(result["maximum"])
        jitter = format_measurement(result["jitter"], 2)

        print(
            f"{name:<12}"
            f'{result["target"]:<16}'
            f"{replies:>8}"
            + color(f"{loss_text:>8}", loss_color)
            + f"{average:>7}"
            + f"{minimum:>7}"
            + f"{maximum:>7}"
            + f"{jitter:>8}"
        )

    print(color("-" * width, "grey"))
    print("Latency and jitter measured in milliseconds.")
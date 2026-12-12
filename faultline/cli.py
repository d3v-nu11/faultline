import argparse

VERSION = "1.0.0"


def parse_arguments(args=None):
    parser = argparse.ArgumentParser(
        prog="faultline",
        description="Faultline - Evidence-based network diagnostics"
    )

    modes = parser.add_mutually_exclusive_group()

    for mode, description in [
        ("quick", "Run basic connectivity diagnostics"),
        ("full", "Run comprehensive diagnostics"),
        ("performance", "Measure network performance"),
        ("route", "Trace the network route"),
        ("config", "Analyse network configuration")
    ]:
        modes.add_argument(
            f"--{mode}",
            dest="mode",
            action="store_const",
            const=mode,
            help=description
        )

    modes.add_argument(
        "--history",
        action="store_true",
        help="List saved investigations"
    )

    modes.add_argument(
        "--show",
        metavar="ID",
        help="Display a saved investigation"
    )

    modes.add_argument(
        "--compare",
        nargs=2,
        metavar=("PREVIOUS", "CURRENT"),
        help="Compare two saved investigations"
    )

    parser.add_argument(
        "--save",
        action="store_true",
        help="Save investigation as JSON"
    )

    parser.add_argument(
        "--export",
        choices=["json", "text", "html", "all"],
        help="Save investigation and export selected formats"
    )

    parser.add_argument(
        "--private",
        action="store_true",
        help="Remove sensitive information before saving"
    )

    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable coloured terminal output"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"Faultline v{VERSION}"
    )

    parser.set_defaults(mode="full")

    parsed = parser.parse_args(args)

    if parsed.history or parsed.show or parsed.compare:
        if parsed.save or parsed.export or parsed.private:
            parser.error(
                "Report options require a live diagnostic mode."
            )

    if parsed.private and not (parsed.save or parsed.export):
        parser.error(
            "--private requires --save or --export."
        )

    return parsed


if __name__ == "__main__":
    print(parse_arguments())
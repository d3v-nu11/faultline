import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO

from cli import parse_arguments, VERSION

import terminal_ui


class TestCLI(unittest.TestCase):

    def test_default_mode(self):
        self.assertEqual(parse_arguments([]).mode, "full")

    def test_quick_mode(self):
        self.assertEqual(
            parse_arguments(["--quick"]).mode, "quick"
        )

    def test_full_mode(self):
        self.assertEqual(
            parse_arguments(["--full"]).mode, "full"
        )

    def test_performance_mode(self):
        self.assertEqual(
            parse_arguments(["--performance"]).mode,
            "performance"
        )

    def test_route_mode(self):
        self.assertEqual(
            parse_arguments(["--route"]).mode, "route"
        )

    def test_config_mode(self):
        self.assertEqual(
            parse_arguments(["--config"]).mode, "config"
        )

    def test_no_color(self):
        self.assertTrue(
            parse_arguments(["--no-color"]).no_color
        )

    def test_conflicting_modes(self):
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as error:
                parse_arguments(["--quick", "--full"])

        self.assertEqual(error.exception.code, 2)

    def test_unknown_argument(self):
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as error:
                parse_arguments(["--invalid"])

        self.assertEqual(error.exception.code, 2)

    def test_version(self):
        output = StringIO()

        with redirect_stdout(output):
            with self.assertRaises(SystemExit) as error:
                parse_arguments(["--version"])

        self.assertEqual(error.exception.code, 0)
        self.assertIn(VERSION, output.getvalue())

    def test_help(self):
        output = StringIO()

        with redirect_stdout(output):
            with self.assertRaises(SystemExit) as error:
                parse_arguments(["--help"])

        self.assertEqual(error.exception.code, 0)
        self.assertIn("--quick", output.getvalue())
        self.assertIn("--full", output.getvalue())


class TestTerminalUI(unittest.TestCase):

    def setUp(self):
        patcher = patch.object(
            terminal_ui, "color_enabled", False
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def test_color_disabled(self):
        self.assertEqual(
            terminal_ui.color("PASS", "green"),
            "PASS"
        )

    def test_color_enabled(self):
        terminal_ui.color_enabled = True

        self.assertEqual(
            terminal_ui.color("PASS", "green"),
            "\033[92mPASS\033[0m"
        )

    def test_explicit_no_color(self):
        terminal_ui.configure_color(True)

        self.assertFalse(terminal_ui.color_enabled)

    def test_redirected_output(self):
        with redirect_stdout(StringIO()):
            terminal_ui.configure_color()

        self.assertFalse(terminal_ui.color_enabled)

    def test_measurement_format(self):
        self.assertEqual(
            terminal_ui.format_measurement(10.25, 2),
            "10.25"
        )

    def test_missing_measurement(self):
        self.assertEqual(
            terminal_ui.format_measurement(None),
            "N/A"
        )

    def test_status_indicators(self):
        output = StringIO()

        with redirect_stdout(output):
            terminal_ui.print_status("Gateway", True)
            terminal_ui.print_status("DNS", False)
            terminal_ui.print_status("DHCP", None)

        result = output.getvalue()

        self.assertIn("[ PASS ] Gateway", result)
        self.assertIn("[ FAIL ] DNS", result)
        self.assertIn("[ WARN ] DHCP", result)

    def test_performance_table(self):
        results = {
            "Cloudflare": {
                "target": "1.1.1.1",
                "sent": 5,
                "received": 5,
                "packet_loss": 0,
                "average": 10.2,
                "minimum": 9.0,
                "maximum": 12.0,
                "jitter": 1.25
            }
        }

        output = StringIO()

        with redirect_stdout(output):
            terminal_ui.print_performance_table(results)

        result = output.getvalue()

        self.assertIn("Cloudflare", result)
        self.assertIn("1.1.1.1", result)
        self.assertIn("5/5", result)
        self.assertIn("0.0%", result)
        self.assertIn("10.2", result)
        self.assertIn("1.25", result)

    def test_unavailable_performance_data(self):
        output = StringIO()

        with redirect_stdout(output):
            terminal_ui.print_performance_table(
                {"Google": None}
            )

        self.assertIn(
            "Measurement unavailable",
            output.getvalue()
        )


if __name__ == "__main__":
    unittest.main()
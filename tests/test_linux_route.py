import unittest
import subprocess

from unittest.mock import patch

from linux_route import (
    parse_linux_traceroute,
    trace_linux_route
)

from route_trace import trace_route


SAMPLE_OUTPUT = """
traceroute to 1.1.1.1 (1.1.1.1), 15 hops max
 1  192.168.4.1  1.2 ms  1.4 ms  1.3 ms
 2  100.72.0.2  3.2 ms  3.4 ms  3.1 ms
 3  * * *
 4  1.1.1.1  10.2 ms  10.4 ms  10.1 ms
"""


class TestLinuxRoute(unittest.TestCase):

    def test_successful_traceroute(self):
        result = parse_linux_traceroute(
            SAMPLE_OUTPUT, "1.1.1.1"
        )

        self.assertTrue(result["reached"])
        self.assertEqual(len(result["hops"]), 4)

    def test_unresponsive_hop(self):
        result = parse_linux_traceroute(
            SAMPLE_OUTPUT, "1.1.1.1"
        )

        hop = result["hops"][2]

        self.assertIsNone(hop["address"])
        self.assertEqual(hop["responses"], ["*", "*", "*"])

    def test_destination_not_reached(self):
        output = """
        1  192.168.4.1  1 ms  2 ms  1 ms
        2  * * *
        """

        result = parse_linux_traceroute(
            output, "1.1.1.1"
        )

        self.assertFalse(result["reached"])

    def test_multiple_router_addresses(self):
        output = """
        1  192.168.4.1  1 ms  192.168.4.2  2 ms  3 ms
        """

        result = parse_linux_traceroute(
            output, "1.1.1.1"
        )

        self.assertEqual(
            result["hops"][0]["addresses"],
            ["192.168.4.1", "192.168.4.2"]
        )

    def test_unreachable_annotation(self):
        output = """
        1  1.1.1.1  10 ms !H  11 ms !H  10 ms !H
        """

        result = parse_linux_traceroute(
            output, "1.1.1.1"
        )

        self.assertFalse(result["reached"])

    def test_invalid_output(self):
        self.assertIsNone(
            parse_linux_traceroute(
                "Invalid output", "1.1.1.1"
            )
        )

    @patch("linux_route.subprocess.run")
    def test_missing_utility(self, mock_run):
        mock_run.side_effect = FileNotFoundError

        self.assertIsNone(trace_linux_route())

    @patch("linux_route.subprocess.run")
    def test_timeout(self, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(
            "traceroute", 60
        )

        self.assertIsNone(trace_linux_route())

    @patch("linux_route.subprocess.run")
    def test_execution_error(self, mock_run):
        mock_run.return_value.returncode = 1

        self.assertIsNone(trace_linux_route())

    @patch("route_trace.trace_linux_route")
    @patch("route_trace.platform.system", return_value="Linux")
    def test_linux_backend_selection(
        self, mock_os, mock_trace
    ):
        mock_trace.return_value = {"reached": True}

        result = trace_route()

        self.assertTrue(result["reached"])

        mock_trace.assert_called_once_with("1.1.1.1")


if __name__ == "__main__":
    unittest.main()
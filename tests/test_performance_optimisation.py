
import unittest
import subprocess

from unittest.mock import patch

from linux_performance import (
    measure_linux_latency,
    parse_linux_ping
)

from performance import measure_multiple_targets


class TestPerformanceOptimisation(unittest.TestCase):

    @patch("linux_performance.subprocess.run")
    def test_ping_deadline(self, mock_run):
        mock_run.return_value.returncode = 2

        measure_linux_latency(count=5)

        arguments = mock_run.call_args.args[0]
        options = mock_run.call_args.kwargs

        self.assertIn("-w", arguments)

        index = arguments.index("-w")

        self.assertEqual(arguments[index + 1], "7")
        self.assertEqual(options["timeout"], 10)

    @patch("linux_performance.subprocess.run")
    def test_timeout_handling(self, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(
            "ping", 10
        )

        self.assertIsNone(measure_linux_latency())

    def test_zero_packet_count(self):
        self.assertIsNone(
            parse_linux_ping(
                "0 packets transmitted, 0 received",
                "1.1.1.1",
                0
            )
        )

    @patch("performance.measure_latency")
    @patch("performance.platform.system", return_value="Linux")
    def test_multiple_targets(self, mock_os, mock_ping):
        mock_ping.side_effect = lambda target: {
            "target": target
        }

        results = measure_multiple_targets()

        self.assertEqual(len(results), 3)

        self.assertEqual(
            results["Cloudflare"]["target"], "1.1.1.1"
        )

        self.assertEqual(
            results["Google"]["target"], "8.8.8.8"
        )

        self.assertEqual(
            results["Quad9"]["target"], "9.9.9.9"
        )

        self.assertEqual(mock_ping.call_count, 3)


if __name__ == "__main__":
    unittest.main()

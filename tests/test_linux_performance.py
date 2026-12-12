import unittest

from unittest.mock import patch

from linux_performance import (
    parse_linux_ping,
    measure_linux_latency
)

from performance import measure_latency


SAMPLE_OUTPUT = """
PING 1.1.1.1 (1.1.1.1) 56(84) bytes of data.
64 bytes from 1.1.1.1: icmp_seq=1 ttl=57 time=10.2 ms
64 bytes from 1.1.1.1: icmp_seq=2 ttl=57 time=11.4 ms
64 bytes from 1.1.1.1: icmp_seq=3 ttl=57 time=10.8 ms

--- 1.1.1.1 ping statistics ---
3 packets transmitted, 3 received, 0% packet loss
"""


class TestLinuxPerformance(unittest.TestCase):

    def test_successful_measurement(self):
        result = parse_linux_ping(
            SAMPLE_OUTPUT, "1.1.1.1", 3
        )

        self.assertEqual(result["received"], 3)
        self.assertEqual(result["packet_loss"], 0)
        self.assertEqual(result["average"], 10.8)
        self.assertEqual(result["minimum"], 10.2)
        self.assertEqual(result["maximum"], 11.4)
        self.assertEqual(result["jitter"], 0.9)

    def test_total_packet_loss(self):
        output = """
        5 packets transmitted, 0 received, 100% packet loss
        """

        result = parse_linux_ping(
            output, "1.1.1.1", 5
        )

        self.assertEqual(result["packet_loss"], 100)
        self.assertEqual(result["received"], 0)
        self.assertIsNone(result["average"])
        self.assertIsNone(result["jitter"])

    def test_partial_packet_loss(self):
        output = """
        64 bytes from 1.1.1.1: icmp_seq=1 ttl=57 time=10.5 ms
        2 packets transmitted, 1 received, 50% packet loss
        """

        result = parse_linux_ping(
            output, "1.1.1.1", 2
        )

        self.assertEqual(result["packet_loss"], 50)
        self.assertEqual(result["average"], 10.5)

    def test_invalid_output(self):
        self.assertIsNone(
            parse_linux_ping("Invalid", "1.1.1.1", 5)
        )

    def test_inconsistent_sample_count(self):
        output = """
        5 packets transmitted, 3 received, 40% packet loss
        """

        self.assertIsNone(
            parse_linux_ping(output, "1.1.1.1", 5)
        )

    @patch("linux_performance.subprocess.run")
    def test_missing_ping_utility(self, mock_run):
        mock_run.side_effect = FileNotFoundError

        self.assertIsNone(measure_linux_latency())

    @patch("linux_performance.subprocess.run")
    def test_execution_error(self, mock_run):
        mock_run.return_value.returncode = 2

        self.assertIsNone(measure_linux_latency())

    def test_invalid_packet_count(self):
        self.assertIsNone(
            measure_linux_latency(count=0)
        )

    @patch("performance.measure_linux_latency")
    @patch("performance.platform.system", return_value="Linux")
    def test_linux_backend_selection(self, mock_os, mock_ping):
        mock_ping.return_value = {"packet_loss": 0}

        result = measure_latency("1.1.1.1", 5)

        self.assertEqual(result["packet_loss"], 0)

        mock_ping.assert_called_once_with("1.1.1.1", 5)


if __name__ == "__main__":
    unittest.main()
import unittest
import subprocess

from unittest.mock import patch

from linux_network import (
    parse_default_gateway,
    get_linux_gateway
)


class TestLinuxNetwork(unittest.TestCase):

    def test_valid_gateway(self):
        output = """
        [
            {
                "dst": "default",
                "gateway": "192.168.4.1",
                "dev": "eth0",
                "metric": 100
            }
        ]
        """

        self.assertEqual(
            parse_default_gateway(output),
            "192.168.4.1"
        )

    def test_no_default_route(self):
        self.assertIsNone(parse_default_gateway("[]"))

    def test_invalid_json(self):
        self.assertIsNone(
            parse_default_gateway("Invalid output")
        )

    def test_invalid_gateway(self):
        output = '[{"gateway": "invalid"}]'

        self.assertIsNone(
            parse_default_gateway(output)
        )

    def test_multiple_gateways(self):
        output = """
        [
            {"gateway": "192.168.1.1"},
            {"gateway": "10.0.0.1"}
        ]
        """

        self.assertIsNone(
            parse_default_gateway(output)
        )

    @patch("linux_network.subprocess.run")
    def test_gateway_discovery(self, mock_run):
        mock_run.return_value.stdout = (
            '[{"gateway": "192.168.4.1"}]'
        )

        self.assertEqual(
            get_linux_gateway(),
            "192.168.4.1"
        )

    @patch("linux_network.subprocess.run")
    def test_missing_utility(self, mock_run):
        mock_run.side_effect = FileNotFoundError

        self.assertIsNone(get_linux_gateway())

    @patch("linux_network.subprocess.run")
    def test_command_timeout(self, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(
            "ip", 10
        )

        self.assertIsNone(get_linux_gateway())


if __name__ == "__main__":
    unittest.main()
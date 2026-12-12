import unittest
import json

from unittest.mock import patch

from linux_adapters import (
    parse_linux_adapters,
    get_linux_adapters
)


SAMPLE_INTERFACES = json.dumps([
    {
        "ifindex": 2,
        "ifname": "enp0s31f6",
        "flags": ["UP", "LOWER_UP"],
        "operstate": "UP",
        "addr_info": [
            {
                "family": "inet",
                "local": "192.168.4.123",
                "prefixlen": 22
            },
            {
                "family": "inet6",
                "local": "fe80::1234",
                "prefixlen": 64
            }
        ]
    },
    {
        "ifindex": 3,
        "ifname": "wlp3s0",
        "flags": [],
        "operstate": "DOWN",
        "addr_info": []
    }
])


SAMPLE_ROUTES = json.dumps([
    {
        "dst": "default",
        "gateway": "192.168.4.1",
        "dev": "enp0s31f6",
        "metric": 100
    }
])


class TestLinuxAdapters(unittest.TestCase):

    def test_adapter_discovery(self):
        adapters = parse_linux_adapters(
            SAMPLE_INTERFACES, SAMPLE_ROUTES
        )

        self.assertEqual(len(adapters), 2)

    def test_interface_name_and_index(self):
        adapters = parse_linux_adapters(
            SAMPLE_INTERFACES, SAMPLE_ROUTES
        )

        self.assertEqual(adapters[0]["name"], "enp0s31f6")
        self.assertEqual(adapters[0]["index"], 2)

    def test_connected_interface(self):
        adapters = parse_linux_adapters(
            SAMPLE_INTERFACES, SAMPLE_ROUTES
        )

        self.assertEqual(adapters[0]["status"], "Up")

    def test_disconnected_interface(self):
        adapters = parse_linux_adapters(
            SAMPLE_INTERFACES, SAMPLE_ROUTES
        )

        self.assertEqual(
            adapters[1]["status"],
            "Disconnected"
        )

    def test_ipv4_address_filtering(self):
        adapters = parse_linux_adapters(
            SAMPLE_INTERFACES, SAMPLE_ROUTES
        )

        self.assertEqual(
            adapters[0]["ipv4"],
            [{
                "IPAddress": "192.168.4.123",
                "PrefixLength": 22
            }]
        )

    def test_gateway_association(self):
        adapters = parse_linux_adapters(
            SAMPLE_INTERFACES, SAMPLE_ROUTES
        )

        self.assertEqual(
            adapters[0]["gateway"],
            ["192.168.4.1"]
        )

        self.assertEqual(adapters[1]["gateway"], [])

    def test_unavailable_route_data(self):
        adapters = parse_linux_adapters(
            SAMPLE_INTERFACES
        )

        self.assertIsNone(adapters[0]["gateway"])

    def test_invalid_json(self):
        self.assertIsNone(
            parse_linux_adapters("invalid")
        )

    @patch("linux_adapters.run_ip_command")
    def test_command_integration(self, mock_command):
        mock_command.side_effect = [
            SAMPLE_INTERFACES,
            SAMPLE_ROUTES
        ]

        adapters = get_linux_adapters()

        self.assertEqual(len(adapters), 2)
        self.assertEqual(mock_command.call_count, 2)

    @patch("linux_adapters.subprocess.run")
    def test_missing_ip_utility(self, mock_run):
        mock_run.side_effect = FileNotFoundError

        self.assertIsNone(get_linux_adapters())


if __name__ == "__main__":
    unittest.main()
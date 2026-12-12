import unittest

from unittest.mock import patch

from linux_configuration import (
    parse_dns_servers,
    get_linux_dns,
    get_active_profiles,
    parse_dhcp_method,
    parse_dhcp_server,
    get_linux_dhcp,
    run_command
)


PROFILE_ID = "12345678-1234-1234-1234-123456789abc"

ADAPTER = {
    "name": "eth0",
    "index": 2,
    "description": "Linux physical network interface"
}


class TestLinuxConfiguration(unittest.TestCase):

    def test_dns_parsing(self):
        result = parse_dns_servers(
            "192.168.4.1\n1.1.1.1"
        )

        self.assertEqual(
            result,
            ["192.168.4.1", "1.1.1.1"]
        )

    def test_ipv6_dns(self):
        result = parse_dns_servers(
            "2606:4700:4700::1111"
        )

        self.assertEqual(
            result,
            ["2606:4700:4700::1111"]
        )

    def test_duplicate_dns_servers(self):
        result = parse_dns_servers(
            "1.1.1.1\n1.1.1.1"
        )

        self.assertEqual(result, ["1.1.1.1"])

    def test_invalid_dns_information(self):
        self.assertIsNone(
            parse_dns_servers("Unavailable")
        )

    @patch("linux_configuration.run_command")
    def test_dns_discovery(self, mock_command):
        mock_command.return_value = "192.168.4.1"

        self.assertEqual(
            get_linux_dns("eth0"),
            ["192.168.4.1"]
        )

    @patch("linux_configuration.run_command")
    def test_dns_fallback(self, mock_command):
        mock_command.side_effect = [
            None,
            "Link 2 (eth0): 1.1.1.1 8.8.8.8"
        ]

        self.assertEqual(
            get_linux_dns("eth0"),
            ["1.1.1.1", "8.8.8.8"]
        )

    @patch("linux_configuration.run_command")
    def test_unavailable_dns(self, mock_command):
        mock_command.return_value = None

        self.assertIsNone(get_linux_dns("eth0"))

    def test_dhcp_methods(self):
        self.assertIs(parse_dhcp_method("auto"), True)
        self.assertIs(parse_dhcp_method("manual"), False)
        self.assertIsNone(parse_dhcp_method(None))
        self.assertIsNone(parse_dhcp_method("unknown"))

    def test_dhcp_server_parsing(self):
        result = parse_dhcp_server(
            "dhcp_server_identifier = 192.168.4.1"
        )

        self.assertEqual(result, "192.168.4.1")

    def test_invalid_dhcp_server(self):
        self.assertIsNone(
            parse_dhcp_server(
                "dhcp_server_identifier = 999.1.1.1"
            )
        )

    @patch("linux_configuration.run_command")
    def test_active_profile_discovery(self, mock_command):
        mock_command.return_value = (
            f"{PROFILE_ID}:eth0"
        )

        self.assertEqual(
            get_active_profiles(),
            {"eth0": PROFILE_ID}
        )

    @patch("linux_configuration.run_command")
    def test_dhcp_discovery(self, mock_command):
        mock_command.side_effect = [
            "auto",
            "dhcp_server_identifier = 192.168.4.1"
        ]

        result = get_linux_dhcp(
            ADAPTER,
            {"eth0": PROFILE_ID}
        )

        self.assertIs(result["dhcp_enabled"], True)

        self.assertEqual(
            result["dhcp_server"],
            "192.168.4.1"
        )

    def test_unknown_dhcp_configuration(self):
        result = get_linux_dhcp(ADAPTER, {})

        self.assertIsNone(result["dhcp_enabled"])
        self.assertIsNone(result["dhcp_server"])

    @patch("linux_configuration.subprocess.run")
    def test_missing_utility(self, mock_run):
        mock_run.side_effect = FileNotFoundError

        self.assertIsNone(
            run_command(["nmcli"])
        )


if __name__ == "__main__":
    unittest.main()
import unittest

from unittest.mock import patch

from adapters import get_adapters, classify_adapter
from dhcp import get_dhcp_configuration
from configuration import assess_configuration
from advanced_diagnosis import collect_configuration_evidence


def sample_adapter():
    return {
        "name": "eth0",
        "index": 2,
        "description": "Linux physical network interface",
        "status": "Up",
        "ipv4": [
            {
                "IPAddress": "192.168.4.123",
                "PrefixLength": 22
            }
        ],
        "gateway": ["192.168.4.1"],
        "dns": None
    }


class TestPlatformConfiguration(unittest.TestCase):

    @patch("adapters.get_windows_adapters")
    @patch("adapters.platform.system", return_value="Windows")
    def test_windows_adapter_selection(self, mock_os, mock_get):
        mock_get.return_value = [sample_adapter()]

        self.assertEqual(len(get_adapters()), 1)
        mock_get.assert_called_once()

    @patch("adapters.get_linux_dns")
    @patch("adapters.get_linux_adapters")
    @patch("adapters.platform.system", return_value="Linux")
    def test_linux_adapter_selection(
        self, mock_os, mock_get, mock_dns
    ):
        mock_get.return_value = [sample_adapter()]
        mock_dns.return_value = ["192.168.4.1"]

        adapters = get_adapters()

        self.assertEqual(
            adapters[0]["dns"], ["192.168.4.1"]
        )

    @patch("adapters.get_linux_adapters", return_value=None)
    @patch("adapters.platform.system", return_value="Linux")
    def test_unavailable_linux_adapters(self, mock_os, mock_get):
        self.assertIsNone(get_adapters())

    def test_linux_physical_classification(self):
        self.assertEqual(
            classify_adapter(sample_adapter()),
            "Likely physical"
        )

    @patch("dhcp.get_windows_dhcp_configuration")
    @patch("dhcp.platform.system", return_value="Windows")
    def test_windows_dhcp_selection(self, mock_os, mock_get):
        mock_get.return_value = []

        self.assertEqual(get_dhcp_configuration(), [])
        mock_get.assert_called_once()

    @patch("dhcp.get_linux_dhcp")
    @patch("dhcp.get_active_profiles")
    @patch("dhcp.platform.system", return_value="Linux")
    def test_linux_dhcp_selection(
        self, mock_os, mock_profiles, mock_dhcp
    ):
        mock_profiles.return_value = {}
        mock_dhcp.return_value = {"dhcp_enabled": True}

        records = get_dhcp_configuration(
            [sample_adapter()]
        )

        self.assertEqual(
            records[0]["dhcp_enabled"], True
        )

    @patch("dhcp.get_linux_adapters", return_value=None)
    @patch("dhcp.platform.system", return_value="Linux")
    def test_unavailable_linux_dhcp(self, mock_os, mock_get):
        self.assertIsNone(get_dhcp_configuration())

    def test_unknown_configuration_findings(self):
        adapter = sample_adapter()
        adapter["gateway"] = None

        findings = assess_configuration(adapter)

        self.assertIn(
            "Default gateway information unavailable.",
            findings
        )

        self.assertIn(
            "DNS configuration information unavailable.",
            findings
        )

    def test_unknown_evidence_preserved(self):
        adapter = sample_adapter()
        adapter["gateway"] = None

        evidence = collect_configuration_evidence(adapter)

        self.assertIsNone(evidence["gateway_configured"])
        self.assertIsNone(evidence["dns_configured"])

    def test_confirmed_missing_configuration(self):
        adapter = sample_adapter()
        adapter["gateway"] = []
        adapter["dns"] = []

        evidence = collect_configuration_evidence(adapter)

        self.assertIs(evidence["gateway_configured"], False)
        self.assertIs(evidence["dns_configured"], False)


if __name__ == "__main__":
    unittest.main()
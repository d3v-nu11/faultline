import unittest

from subnet import analyse_subnet
from adapters import classify_adapter, get_primary_adapter
from dhcp import get_adapter_dhcp
from configuration import assess_configuration


def example_adapter():
    return {
        "name": "Ethernet",
        "index": 10,
        "description": "Realtek PCIe GbE Family Controller",
        "status": "Up",
        "ipv4": [
            {
                "IPAddress": "192.168.4.51",
                "PrefixLength": 22
            }
        ],
        "gateway": ["192.168.4.1"],
        "dns": ["192.168.4.1"]
    }


class TestSubnet(unittest.TestCase):

    def test_normal_subnet(self):
        result = analyse_subnet("192.168.4.51", 22)
        self.assertEqual(result["network_address"], "192.168.4.0")
        self.assertEqual(result["broadcast_address"], "192.168.7.255")
        self.assertEqual(result["usable_hosts"], 1022)

    def test_link_local(self):
        result = analyse_subnet("169.254.10.20", 16)
        self.assertTrue(result["link_local"])

    def test_point_to_point(self):
        result = analyse_subnet("10.0.0.0", 31)
        self.assertEqual(result["usable_hosts"], 2)

    def test_single_host(self):
        result = analyse_subnet("10.0.0.1", 32)
        self.assertEqual(result["usable_hosts"], 1)

    def test_invalid_address(self):
        self.assertIsNone(analyse_subnet("999.1.1.1", 24))


class TestAdapters(unittest.TestCase):

    def test_classification(self):
        self.assertEqual(
            classify_adapter(example_adapter()),
            "Likely physical"
        )

        self.assertEqual(
            classify_adapter({"description": "VirtualBox Adapter"}),
            "Virtual"
        )

        self.assertEqual(
            classify_adapter({"description": "Unknown Adapter"}),
            "Unknown"
        )

    def test_primary_adapter(self):
        adapter = example_adapter()

        result = get_primary_adapter(
            [adapter], "192.168.4.51"
        )

        self.assertEqual(result["index"], 10)

    def test_ambiguous_adapter(self):
        adapters = [example_adapter(), example_adapter()]

        self.assertIsNone(
            get_primary_adapter(adapters, "192.168.4.51")
        )


class TestDHCP(unittest.TestCase):

    def test_matching_interface(self):
        records = [
            {"index": 5, "dhcp_enabled": False},
            {"index": 10, "dhcp_enabled": True}
        ]

        result = get_adapter_dhcp(records, 10)
        self.assertTrue(result["dhcp_enabled"])

    def test_missing_interface(self):
        self.assertIsNone(
            get_adapter_dhcp([{"index": 5}], 10)
        )


class TestConfiguration(unittest.TestCase):

    def test_healthy_configuration(self):
        result = assess_configuration(example_adapter())

        self.assertIn(
            "No configuration faults detected by the current checks.",
            result
        )

    def test_possible_dhcp_failure(self):
        adapter = example_adapter()

        adapter["ipv4"] = [
            {
                "IPAddress": "169.254.10.20",
                "PrefixLength": 16
            }
        ]

        result = assess_configuration(
            adapter, {"dhcp_enabled": True}
        )

        self.assertTrue(
            any("Possible DHCP failure" in item for item in result)
        )

    def test_disconnected_adapter(self):
        adapter = example_adapter()
        adapter["status"] = "Disconnected"

        result = assess_configuration(adapter)

        self.assertEqual(
            result,
            ["Adapter disconnected. Assessment skipped."]
        )

    def test_missing_configuration(self):
        adapter = example_adapter()
        adapter["ipv4"] = []
        adapter["gateway"] = [None]
        adapter["dns"] = [None]

        result = assess_configuration(adapter)

        self.assertIn("No valid IPv4 configuration detected.", result)
        self.assertIn("No IPv4 default gateway configured.", result)
        self.assertIn("No DNS servers detected.", result)

    def test_mixed_addresses(self):
        adapter = example_adapter()

        adapter["ipv4"].append({
            "IPAddress": "169.254.10.20",
            "PrefixLength": 16
        })

        result = assess_configuration(
            adapter, {"dhcp_enabled": True}
        )

        self.assertFalse(
            any("Possible DHCP failure" in item for item in result)
        )

    def test_unavailable_adapter(self):
        self.assertEqual(
            assess_configuration(None),
            ["Network adapter information unavailable."]
        )


if __name__ == "__main__":
    unittest.main()
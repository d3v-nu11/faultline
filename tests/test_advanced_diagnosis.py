import unittest

from advanced_diagnosis import (
    collect_evidence,
    collect_configuration_evidence,
    classify_fault,
    analyse_findings
)


def healthy_connectivity():
    return {
        "gateway_reachable": True,
        "external_tcp": True,
        "dns_resolution": True,
        "icmp_reachable": ["Cloudflare", "Google", "Quad9"],
        "icmp_no_reply": [],
        "icmp_packet_loss": [],
        "icmp_unavailable": [],
        "route_reached": True
    }


def healthy_configuration():
    return {
        "adapter_available": True,
        "adapter_connected": True,
        "valid_ipv4": True,
        "link_local_only": False,
        "dhcp_enabled": True,
        "gateway_configured": True,
        "dns_configured": True
    }


class TestAdvancedDiagnosis(unittest.TestCase):

    def test_healthy_network(self):
        report = classify_fault(
            healthy_connectivity(),
            healthy_configuration()
        )

        self.assertEqual(
            report["classification"], "No faults detected"
        )

    def test_dns_failure(self):
        connectivity = healthy_connectivity()
        connectivity["dns_resolution"] = False

        report = classify_fault(
            connectivity, healthy_configuration()
        )

        self.assertEqual(
            report["classification"], "Possible DNS failure"
        )

    def test_tcp_failure(self):
        connectivity = healthy_connectivity()
        connectivity["external_tcp"] = False

        report = classify_fault(
            connectivity, healthy_configuration()
        )

        self.assertEqual(
            report["classification"],
            "Possible TCP connectivity issue"
        )

    def test_gateway_icmp_restriction(self):
        connectivity = healthy_connectivity()
        connectivity["gateway_reachable"] = False

        report = classify_fault(
            connectivity, healthy_configuration()
        )

        self.assertEqual(
            report["classification"],
            "Possible gateway ICMP restriction"
        )

    def test_upstream_failure(self):
        connectivity = {
            "gateway_reachable": True,
            "external_tcp": False,
            "dns_resolution": False,
            "icmp_reachable": [],
            "route_reached": False
        }

        report = classify_fault(
            connectivity, healthy_configuration()
        )

        self.assertEqual(
            report["classification"],
            "Possible upstream connectivity issue"
        )

    def test_dhcp_failure(self):
        configuration = healthy_configuration()
        configuration["link_local_only"] = True
        configuration["gateway_configured"] = False

        connectivity = {
            "gateway_reachable": None,
            "external_tcp": False,
            "dns_resolution": False,
            "icmp_reachable": [],
            "route_reached": False
        }

        report = classify_fault(connectivity, configuration)

        self.assertEqual(
            report["classification"], "Possible DHCP failure"
        )

    def test_packet_loss(self):
        connectivity = healthy_connectivity()
        connectivity["icmp_packet_loss"] = ["Google"]

        report = classify_fault(
            connectivity, healthy_configuration()
        )

        self.assertEqual(
            report["classification"], "ICMP packet loss detected"
        )

    def test_insufficient_evidence(self):
        report = classify_fault({}, {})

        self.assertEqual(
            report["classification"], "Inconclusive"
        )

    def test_simultaneous_faults(self):
        connectivity = healthy_connectivity()
        connectivity["dns_resolution"] = False
        connectivity["gateway_reachable"] = False
        connectivity["icmp_packet_loss"] = ["Google"]

        report = analyse_findings(
            connectivity, healthy_configuration()
        )

        self.assertEqual(
            report["classification"], "Possible DNS failure"
        )

        self.assertEqual(
            len(report["additional_findings"]), 3
        )

    def test_contradictory_link_local_evidence(self):
        configuration = healthy_configuration()
        configuration["link_local_only"] = True

        report = analyse_findings(
            healthy_connectivity(), configuration
        )

        self.assertTrue(
            any(
                "link-local" in note
                for note in report["evidence_notes"]
            )
        )

    def test_missing_performance_data(self):
        connectivity = healthy_connectivity()
        connectivity["icmp_unavailable"] = ["Google"]

        report = analyse_findings(
            connectivity, healthy_configuration()
        )

        self.assertIn(
            "Performance data unavailable for Google.",
            report["evidence_notes"]
        )

    def test_healthy_report_has_no_additional_findings(self):
        report = analyse_findings(
            healthy_connectivity(),
            healthy_configuration()
        )

        self.assertEqual(report["additional_findings"], [])
        self.assertEqual(report["evidence_notes"], [])


class TestEvidenceCollection(unittest.TestCase):

    def test_collect_performance_evidence(self):
        results = {
            "Cloudflare": {
                "received": 5,
                "packet_loss": 0
            },
            "Google": {
                "received": 3,
                "packet_loss": 40
            },
            "Quad9": None
        }

        evidence = collect_evidence(
            True, True, True, results, {"reached": True}
        )

        self.assertEqual(
            evidence["icmp_reachable"],
            ["Cloudflare", "Google"]
        )

        self.assertEqual(
            evidence["icmp_packet_loss"], ["Google"]
        )

        self.assertEqual(
            evidence["icmp_unavailable"], ["Quad9"]
        )

    def test_missing_configuration(self):
        evidence = collect_configuration_evidence(None)

        self.assertFalse(evidence["adapter_available"])
        self.assertIsNone(evidence["adapter_connected"])

    def test_missing_route(self):
        evidence = collect_evidence(
            None, False, False, {}, None
        )

        self.assertIsNone(evidence["route_reached"])


if __name__ == "__main__":
    unittest.main()
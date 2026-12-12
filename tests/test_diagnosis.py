import unittest
from diagnosis import diagnose


class TestDiagnosis(unittest.TestCase):

    def test_healthy_network(self):
        result = diagnose(True, True, True)
        self.assertIn("No faults detected", result)

    def test_dns_failure(self):
        result = diagnose(True, True, False)
        self.assertIn("Possible DNS resolution failure", result)

    def test_upstream_failure(self):
        result = diagnose(True, False, False)
        self.assertIn("Possible upstream connectivity issue", result)

    def test_local_network_failure(self):
        result = diagnose(False, False, False)
        self.assertIn("Possible local network or routing issue", result)

    def test_icmp_restriction(self):
        result = diagnose(False, True, True)
        self.assertIn("Gateway may block ICMP", result)

    def test_insufficient_evidence(self):
        result = diagnose(None, False, False)
        self.assertIn("Insufficient evidence", result)


if __name__ == "__main__":
    unittest.main()
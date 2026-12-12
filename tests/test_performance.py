import unittest
from unittest.mock import patch
from types import SimpleNamespace
from performance import measure_latency, assess_performance

def setUpModule():
    platform_patch = patch(
        "performance.platform.system",
        return_value="Windows"
    )

    platform_patch.start()

    unittest.addModuleCleanup(
        platform_patch.stop
    )

class TestPerformance(unittest.TestCase):

    def simulate_ping(self, samples, count=5):
        output = ""

        for sample in samples:
            output += (
                f"Reply from 1.1.1.1: bytes=32 "
                f"time={sample}ms TTL=57\n"
            )

        output += (f"Packets: Sent = {count}, Received = {len(samples)}, "
                   f"Lost = {count - len(samples)}\n")

        with patch("performance.subprocess.run",
                   return_value=SimpleNamespace(stdout=output)):
            return measure_latency(count=count)

    def test_average_latency(self):
        result = self.simulate_ping([10, 12, 14, 16, 18])
        self.assertEqual(result["average"], 14.0)

    def test_minimum_maximum(self):
        result = self.simulate_ping([10, 12, 14, 16, 18])
        self.assertEqual(result["minimum"], 10.0)
        self.assertEqual(result["maximum"], 18.0)

    def test_no_packet_loss(self):
        result = self.simulate_ping([10, 11, 12, 11, 10])
        self.assertEqual(result["packet_loss"], 0.0)

    def test_partial_packet_loss(self):
        result = self.simulate_ping([10, 12, 14])
        self.assertEqual(result["packet_loss"], 40.0)

    def test_total_packet_loss(self):
        result = self.simulate_ping([])
        self.assertEqual(result["packet_loss"], 100.0)
        self.assertIsNone(result["average"])

    def test_jitter(self):
        result = self.simulate_ping([10, 12, 14, 16, 18])
        self.assertEqual(result["jitter"], 2.0)

    def test_single_reply(self):
        result = self.simulate_ping([10])
        self.assertIsNone(result["jitter"])

    def test_invalid_packet_count(self):
        with self.assertRaises(ValueError):
            measure_latency(count=0)

    def test_healthy_assessment(self):
        results = {
            "Cloudflare": {
                "received": 5,
                "packet_loss": 0.0
            }
        }

        self.assertIn(
            "without observed packet loss",
            assess_performance(results)
        )

    def test_packet_loss_assessment(self):
        results = {
            "Cloudflare": {
                "received": 3,
                "packet_loss": 40.0
            }
        }

        self.assertIn(
            "ICMP packet loss detected",
            assess_performance(results)
        )

    def test_no_replies_assessment(self):
        results = {
            "Cloudflare": {
                "received": 0,
                "packet_loss": 100.0
            }
        }

        self.assertIn(
            "No ICMP replies received",
            assess_performance(results)
        )

    def test_unavailable_data(self):
        self.assertIn(
            "Insufficient performance data",
            assess_performance({"Cloudflare": None})
        )


if __name__ == "__main__":
    unittest.main()
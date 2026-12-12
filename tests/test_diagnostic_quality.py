import unittest
from types import SimpleNamespace
from unittest.mock import patch

from faultline import network, performance, route_trace


class TestDiagnosticQuality(unittest.TestCase):
    @patch('performance.platform.system', return_value='Windows')
    @patch('performance.subprocess.run')
    def test_missing_summary_fields(self, run, platform):
        run.return_value = SimpleNamespace(stdout='Packets: Sent = 5')
        self.assertIsNone(performance.measure_latency())

    @patch('performance.platform.system', return_value='Windows')
    @patch('performance.subprocess.run')
    def test_missing_reply_samples(self, run, platform):
        run.return_value = SimpleNamespace(stdout='Packets: Sent = 5, Received = 5, Lost = 0')
        self.assertIsNone(performance.measure_latency())

    @patch('performance.platform.system', return_value='Windows')
    @patch('performance.subprocess.run')
    def test_inconsistent_packet_totals(self, run, platform):
        run.return_value = SimpleNamespace(stdout='Packets: Sent = 5, Received = 0, Lost = 2')
        self.assertIsNone(performance.measure_latency())

    @patch('performance.platform.system', return_value='Windows')
    @patch('performance.subprocess.run')
    def test_actual_total_loss(self, run, platform):
        run.return_value = SimpleNamespace(stdout='Packets: Sent = 5, Received = 0, Lost = 5')
        self.assertEqual(performance.measure_latency()['packet_loss'], 100)

    @patch('network.subprocess.run')
    def test_gateway_command_error_is_unknown(self, run):
        run.return_value = SimpleNamespace(stdout='General error')
        self.assertIsNone(network.test_windows_gateway('192.168.1.1'))

    @patch('network.subprocess.run')
    def test_gateway_no_echo_reply(self, run):
        run.return_value = SimpleNamespace(stdout='Packets: Sent = 2, Received = 0, Lost = 2')
        self.assertIs(network.test_windows_gateway('192.168.1.1'), False)

    @patch('network.subprocess.run')
    def test_gateway_echo_reply(self, run):
        run.return_value = SimpleNamespace(stdout='Reply from 192.168.1.1: TTL=64')
        self.assertIs(network.test_windows_gateway('192.168.1.1'), True)

    @patch('network.subprocess.run')
    def test_duplicate_gateway(self, run):
        run.return_value = SimpleNamespace(stdout='192.168.1.1\n192.168.1.1\n')
        self.assertEqual(network.get_windows_gateway(), '192.168.1.1')

    @patch('network.subprocess.run')
    def test_ambiguous_gateways(self, run):
        run.return_value = SimpleNamespace(stdout='192.168.1.1\n192.168.2.1\n')
        self.assertIsNone(network.get_windows_gateway())

    @patch('performance.subprocess.run')
    def test_invalid_probe_target(self, run):
        for value in ('-t', 'example.com', None, '::1'):
            self.assertIsNone(performance.measure_latency(value))
        run.assert_not_called()

    @patch('route_trace.subprocess.run')
    def test_invalid_route_target(self, run):
        for value in ('-h', 'example.com', None, '::1'):
            self.assertIsNone(route_trace.trace_route(value))
        run.assert_not_called()


if __name__ == '__main__':
    unittest.main()

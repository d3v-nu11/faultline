
import unittest
import subprocess

from unittest.mock import patch

from linux_resolver import (
    parse_resolv_conf,
    get_system_dns,
    print_system_dns
)

from linux_route import trace_linux_route


ROUTE_OUTPUT = """
traceroute to 1.1.1.1 (1.1.1.1)
 1  172.29.224.1  0.3 ms  0.4 ms  0.5 ms
 2  1.1.1.1  12.5 ms  11.6 ms  10.9 ms
"""


class TestLinuxLiveFixes(unittest.TestCase):

    def test_resolver_parsing(self):
        output = """
        # System resolver configuration
        nameserver 10.255.255.254
        nameserver 2606:4700:4700::1111
        """

        self.assertEqual(
            parse_resolv_conf(output),
            ["10.255.255.254", "2606:4700:4700::1111"]
        )

    def test_duplicate_resolvers(self):
        output = """
        nameserver 1.1.1.1
        nameserver 1.1.1.1
        """

        self.assertEqual(
            parse_resolv_conf(output),
            ["1.1.1.1"]
        )

    def test_invalid_resolver(self):
        output = """
        nameserver invalid
        nameserver 999.999.999.999
        search example.local
        """

        self.assertEqual(parse_resolv_conf(output), [])

    @patch("linux_resolver.Path.read_text")
    def test_missing_resolver_file(self, mock_read):
        mock_read.side_effect = FileNotFoundError

        self.assertIsNone(get_system_dns())

    @patch("linux_resolver.get_system_dns")
    @patch("linux_resolver.platform.system", return_value="Windows")
    def test_windows_resolver_skipped(self, mock_os, mock_dns):
        print_system_dns()

        mock_dns.assert_not_called()

    @patch("linux_route.run_traceroute")
    def test_successful_icmp_route(self, mock_route):
        mock_route.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout=ROUTE_OUTPUT,
            stderr=""
        )

        result = trace_linux_route()

        self.assertTrue(result["reached"])
        mock_route.assert_called_once_with(
            "1.1.1.1", use_icmp=True
        )

    @patch("linux_route.run_traceroute")
    def test_udp_fallback(self, mock_route):
        mock_route.side_effect = [
            subprocess.CompletedProcess(
                args=[],
                returncode=1,
                stdout="",
                stderr="socket: Operation not permitted"
            ),
            subprocess.CompletedProcess(
                args=[],
                returncode=0,
                stdout=ROUTE_OUTPUT,
                stderr=""
            )
        ]

        result = trace_linux_route()

        self.assertTrue(result["reached"])
        self.assertEqual(mock_route.call_count, 2)

        mock_route.assert_called_with(
            "1.1.1.1", use_icmp=False
        )

    @patch("linux_route.run_traceroute")
    def test_unrelated_traceroute_failure(self, mock_route):
        mock_route.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="Unexpected error"
        )

        self.assertIsNone(trace_linux_route())
        mock_route.assert_called_once()


if __name__ == "__main__":
    unittest.main()

import unittest

from unittest.mock import patch

from network import get_gateway, test_gateway
from linux_network import test_linux_gateway


class TestPlatformSelection(unittest.TestCase):

    @patch("network.get_windows_gateway")
    @patch("network.platform.system", return_value="Windows")
    def test_windows_gateway_selection(self, mock_os, mock_gateway):
        mock_gateway.return_value = "192.168.4.1"

        self.assertEqual(get_gateway(), "192.168.4.1")
        mock_gateway.assert_called_once()

    @patch("network.get_linux_gateway")
    @patch("network.platform.system", return_value="Linux")
    def test_linux_gateway_selection(self, mock_os, mock_gateway):
        mock_gateway.return_value = "192.168.4.1"

        self.assertEqual(get_gateway(), "192.168.4.1")
        mock_gateway.assert_called_once()

    @patch("network.platform.system", return_value="Darwin")
    def test_unsupported_platform(self, mock_os):
        self.assertIsNone(get_gateway())
        self.assertIsNone(test_gateway("192.168.4.1"))

    @patch("network.test_windows_gateway")
    @patch("network.platform.system", return_value="Windows")
    def test_windows_ping_selection(self, mock_os, mock_ping):
        mock_ping.return_value = True

        self.assertTrue(test_gateway("192.168.4.1"))
        mock_ping.assert_called_once_with("192.168.4.1")

    @patch("network.test_linux_gateway")
    @patch("network.platform.system", return_value="Linux")
    def test_linux_ping_selection(self, mock_os, mock_ping):
        mock_ping.return_value = True

        self.assertTrue(test_gateway("192.168.4.1"))
        mock_ping.assert_called_once_with("192.168.4.1")

    def test_invalid_gateway(self):
        self.assertIsNone(test_gateway("invalid"))
        self.assertIsNone(test_gateway(None))
        self.assertIsNone(
            test_gateway("192.168.1.1\n192.168.2.1")
        )


class TestLinuxPing(unittest.TestCase):

    @patch("linux_network.subprocess.run")
    def test_successful_ping(self, mock_run):
        mock_run.return_value.returncode = 0

        self.assertTrue(
            test_linux_gateway("192.168.4.1")
        )

    @patch("linux_network.subprocess.run")
    def test_failed_ping(self, mock_run):
        mock_run.return_value.returncode = 1

        self.assertIs(
            test_linux_gateway("192.168.4.1"), False
        )

    @patch("linux_network.subprocess.run")
    def test_ping_execution_error(self, mock_run):
        mock_run.return_value.returncode = 2

        self.assertIsNone(
            test_linux_gateway("192.168.4.1")
        )

    @patch("linux_network.subprocess.run")
    def test_missing_ping_utility(self, mock_run):
        mock_run.side_effect = FileNotFoundError

        self.assertIsNone(
            test_linux_gateway("192.168.4.1")
        )


if __name__ == "__main__":
    unittest.main()
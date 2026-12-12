import json
import subprocess
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

import main
from comparison import compare_investigations
from investigation import create_investigation
from linux_resolver import print_system_dns
from linux_route import trace_linux_route
from privacy import create_private_report
from reporting import generate_text_report, generate_html_report
from system_info import get_environment


class TestReleaseReview(unittest.TestCase):
    @patch('system_info.get_os', return_value='Linux')
    @patch('system_info.platform.release', return_value='6.6.87.2-microsoft-standard-WSL2')
    def test_wsl_detection(self, release, os):
        self.assertEqual(get_environment(), 'WSL')

    @patch('system_info.get_os', return_value='Linux')
    @patch('system_info.platform.release', return_value='6.8.0-generic')
    def test_other_linux_detection(self, release, os):
        self.assertEqual(get_environment(), 'Linux (non-WSL detected)')

    @patch('system_info.get_os', return_value='Windows')
    def test_windows_detection(self, os):
        self.assertEqual(get_environment(), 'Windows')

    @patch('linux_resolver.platform.system', return_value='Linux')
    @patch('linux_resolver.get_system_dns', return_value=['10.255.255.254'])
    def test_display_and_return_same_dns(self, dns, os):
        out = StringIO()
        with redirect_stdout(out):
            servers = print_system_dns()
        self.assertEqual(servers, ['10.255.255.254'])
        self.assertIn('10.255.255.254', out.getvalue())
        dns.assert_called_once()

    @patch('main.get_os', return_value='Linux')
    @patch('main.print_configuration_report', return_value=(None, None))
    @patch('main.print_system_dns')
    def test_dns_structured_tristate(self, dns, report, os):
        for servers, configured in ((None, None), ([], False), (['10.255.255.254'], True)):
            with self.subTest(servers=servers), redirect_stdout(StringIO()):
                dns.return_value = servers
                result = main.run_configuration('172.29.238.123')
                self.assertEqual(result['system_dns_servers'], servers)
                self.assertIs(result['system_dns_configured'], configured)
                self.assertIsNone(result['dns_configured'])

    @patch('main.get_os', return_value='Windows')
    @patch('main.print_configuration_report', return_value=(None, None))
    @patch('main.print_system_dns', return_value=None)
    def test_windows_does_not_claim_linux_resolver(self, dns, report, os):
        with redirect_stdout(StringIO()):
            result = main.run_configuration('192.168.4.123')
        self.assertNotIn('system_dns_servers', result)

    def test_resolver_fields_export_and_redaction(self):
        record = create_investigation('full', system={'os':'Linux','environment':'WSL'}, configuration={
            'dns_configured': None, 'system_dns_servers':['10.255.255.254'],
            'system_dns_configured':True, 'system_dns_source':'/etc/resolv.conf'},
            route={'method':'UDP','hops':[{'address':'172.29.224.1'}], 'reached':True})
        self.assertIn('10.255.255.254', generate_text_report(record))
        self.assertIn('10.255.255.254', generate_html_report(record))
        private = create_private_report(record)
        self.assertEqual(private['system']['environment'], 'WSL')
        self.assertIs(private['configuration']['system_dns_configured'], True)
        self.assertEqual(private['route']['method'], 'UDP')
        for output in (json.dumps(private), generate_text_report(private), generate_html_report(private)):
            self.assertNotIn('10.255.255.254', output)
            self.assertNotIn('172.29.224.1', output)
            self.assertNotIn('/etc/resolv.conf', output)

    def test_unrecognised_metadata_redacted(self):
        record = create_investigation('full', system={'os':'Linux','environment':'SECRET'}, route={'method':'SECRET'})
        private = create_private_report(record)
        self.assertNotIn('SECRET', json.dumps(private))

    def test_comparison_context_warnings(self):
        old = create_investigation('full', system={'os':'Windows','environment':'Windows'}, route={'method':'ICMP'})
        new = create_investigation('full', system={'os':'Linux','environment':'WSL'}, route={'method':'UDP'})
        old['created_at'] = '2026-01-01T00:00:00+00:00'
        old['faultline_version'] = '0.6.0'
        notes = compare_investigations(old,new)['limitations']
        for text in ('different operating systems','different execution environments','probe methods differ','different times','versions differ'):
            self.assertTrue(any(text in note for note in notes), text)

    def test_missing_fields_reported_not_false(self):
        old = create_investigation('full', configuration={'dns_configured':True})
        new = create_investigation('full', configuration={'dns_configured':None})
        result = compare_investigations(old,new)
        self.assertEqual(result['configuration_changes'], [])
        self.assertTrue(any('dns_configured' in note for note in result['limitations']))

    @patch('linux_route.run_traceroute')
    def test_route_method_metadata(self, run):
        success = subprocess.CompletedProcess([],0,'1  1.1.1.1  1 ms  2 ms  3 ms','')
        run.return_value = success
        self.assertEqual(trace_linux_route()['method'], 'ICMP')
        run.side_effect = [subprocess.CompletedProcess([],1,'','Operation not permitted'),success]
        self.assertEqual(trace_linux_route()['method'], 'UDP')


if __name__ == '__main__':
    unittest.main()

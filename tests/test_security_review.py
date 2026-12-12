import json
import os
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from faultline.investigation import create_investigation
from faultline.privacy import create_private_report
from faultline.reporting import (generate_html_report, generate_text_report,
                                 load_json_report, save_json_report)
from faultline.report_commands import display_history, display_comparison
from faultline.terminal_ui import safe_terminal_text


class TestSecurityReview(unittest.TestCase):
    def test_terminal_controls_escaped(self):
        value = '\x1b[2J\x9b2J\r\b\x07'
        self.assertEqual(safe_terminal_text(value), r'\x1b[2J\x9b2J\r\x08\x07')

    def test_unicode_format_controls_escaped(self):
        self.assertEqual(safe_terminal_text('a\u202eb\u2066c\u2028d'),
                         r'a\u202eb\u2066c\u2028d')

    def test_single_line_output(self):
        self.assertEqual(safe_terminal_text('a\nb\tc'), r'a\nb\tc')

    def test_multiline_output(self):
        self.assertEqual(safe_terminal_text('a\nb\t\x1b', multiline=True),
                         'a\nb\t' + r'\x1b')

    @patch('faultline.report_commands.list_investigations')
    def test_history_error_display(self, listing):
        listing.return_value = ([], [{'file': 'bad\x1b[2J.json', 'error': 'bad\nID: fake'}])
        output = StringIO()
        with redirect_stdout(output):
            display_history()
        self.assertIn(r'bad\x1b[2J.json', output.getvalue())
        self.assertIn(r'bad\nID: fake', output.getvalue())
        self.assertNotIn('\x1b[2J', output.getvalue())

    @patch('faultline.report_commands.list_investigations')
    def test_history_classification_display(self, listing):
        record = create_investigation('quick', diagnosis={'classification': 'A\nID: fake'})
        listing.return_value = ([record], [])
        output = StringIO()
        with redirect_stdout(output):
            display_history()
        self.assertIn(r'A\nID: fake', output.getvalue())
        self.assertNotIn('\nID: fake', output.getvalue())

    @patch('faultline.report_commands.get_investigation')
    def test_comparison_destination_display(self, get_record):
        name = 'unsafe\nheading'
        old = create_investigation('performance', performance={name: {'target': '1.1.1.1', 'average': 1}})
        new = create_investigation('performance', performance={name: {'target': '1.1.1.1', 'average': 2}})
        get_record.side_effect = [old, new]
        output = StringIO()
        with redirect_stdout(output):
            display_comparison(old['investigation_id'], new['investigation_id'])
        self.assertIn(r'unsafe\nheading', output.getvalue())
        self.assertNotIn('unsafe\nheading', output.getvalue())

    def test_directory_rejected(self):
        with TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'regular file'):
                load_json_report(folder)

    def test_symlink_rejected(self):
        with TemporaryDirectory() as folder:
            target = save_json_report(create_investigation('quick'), folder)
            link = Path(folder) / 'link.json'
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest('Symbolic link creation unavailable on this host')
            with self.assertRaisesRegex(ValueError, 'regular file'):
                load_json_report(link)

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'FIFO not supported')
    def test_fifo_rejected_without_reading(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'pipe.json'
            os.mkfifo(path)
            with self.assertRaisesRegex(ValueError, 'regular file'):
                load_json_report(path)

    def test_html_content_security_policy(self):
        html = generate_html_report(create_investigation('quick'))
        self.assertIn('Content-Security-Policy', html)
        self.assertIn("default-src 'none'", html)
        self.assertIn("form-action 'none'", html)
        self.assertIn('no-referrer', html)

    def test_html_escapes_untrusted_markup(self):
        payload = '<img src=x onerror=alert(1)>'
        record = create_investigation('full', system={'hostname': payload},
                                      diagnosis={'classification': payload, 'evidence': [payload]})
        html = generate_html_report(record)
        self.assertNotIn(payload, html)
        self.assertIn('&lt;img', html)

    def test_private_allowlist_with_unknown_nested_data(self):
        marker = 'SENSITIVE-IDENTIFIER-XYZ'
        record = create_investigation('full',
            system={'os': 'Linux', 'environment': 'WSL', 'hostname': marker},
            configuration={'system_dns_servers': [marker], 'adapter_name': marker, 'valid_ipv4': True},
            connectivity={'external_tcp': True, 'unexpected': marker},
            performance={'Cloudflare': {'target': '1.1.1.1', 'average': 10, 'samples': [marker], 'unexpected': marker},
                         'Google': {'target': marker, 'average': 12}},
            route={'hops': [{'address': marker}], 'reached': True, 'method': 'UDP'},
            diagnosis={'classification': marker, 'confidence': marker, 'evidence': [marker]})
        record['unexpected'] = marker
        private = create_private_report(record)
        for output in (json.dumps(private), generate_text_report(private), generate_html_report(private)):
            self.assertNotIn(marker, output)
        self.assertNotIn('Google', private['performance'])
        self.assertEqual(private['performance']['Cloudflare']['average'], 10)
        self.assertEqual(private['route']['hop_count'], 1)
        self.assertEqual(private['diagnosis']['classification'], 'Inconclusive')


if __name__ == '__main__':
    unittest.main()

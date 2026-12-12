import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from investigation import create_investigation
from history import list_investigations
from privacy import create_private_report
from reporting import (load_json_report, save_json_report, save_text_report,
                       save_html_report, MAX_REPORT_BYTES)


class TestReportReliability(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.record = create_investigation('full')
        self.path = self.root / (self.record['investigation_id'] + '.json')

    def write_record(self, record):
        self.path.write_text(json.dumps(record), encoding='utf-8')

    def test_failed_write_leaves_no_final_file(self):
        for save in (save_json_report, save_text_report, save_html_report):
            with self.subTest(save=save.__name__), patch('reporting.os.fsync', side_effect=OSError('disk error')):
                with self.assertRaises(OSError):
                    save(self.record, self.root)
                self.assertEqual(list(self.root.iterdir()), [])

    def test_failed_publication_cleans_temporary_file(self):
        with patch('reporting.os.link', side_effect=OSError('link unsupported')):
            with self.assertRaises(OSError):
                save_json_report(self.record, self.root)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_success_leaves_only_final_file(self):
        saved = save_json_report(self.record, self.root)
        self.assertEqual(list(self.root.iterdir()), [saved])
        self.assertEqual(load_json_report(saved), self.record)

    def test_duplicate_publish_preserves_original(self):
        saved = save_json_report(self.record, self.root)
        content = saved.read_bytes()
        self.record['mode'] = 'quick'
        with self.assertRaises(FileExistsError):
            save_json_report(self.record, self.root)
        self.assertEqual(saved.read_bytes(), content)
        self.assertEqual(list(self.root.iterdir()), [saved])

    def test_oversized_input_rejected(self):
        self.path.write_bytes(b' ' * (MAX_REPORT_BYTES + 1))
        with self.assertRaisesRegex(ValueError, 'size limit'):
            load_json_report(self.path)

    def test_duplicate_json_fields_rejected(self):
        self.path.write_text('{"schema_version": 1, "schema_version": 1}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            load_json_report(self.path)

    def test_nonfinite_json_rejected(self):
        for value in ('NaN', 'Infinity', '-Infinity', '1e999'):
            with self.subTest(value=value):
                text = json.dumps(self.record)[:-1] + ', "extra": ' + value + '}'
                self.path.write_text(text, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, '[Nn]on-finite'):
                    load_json_report(self.path)

    def test_malformed_sections_rejected(self):
        for key, value in [('system', []), ('diagnosis', 'bad'), ('performance', {'Cloudflare': 3}),
                           ('diagnosis', {'classification': []}), ('privacy_mode', 'false'),
                           ('schema_version', True), ('mode', 'unknown')]:
            with self.subTest(key=key, value=value):
                self.write_record({**self.record, key: value})
                with self.assertRaises(ValueError):
                    load_json_report(self.path)

    def test_terminal_escape_rejected(self):
        self.write_record({**self.record, 'system': {'hostname': '\x1b[2J'}})
        with self.assertRaisesRegex(ValueError, 'control character'):
            load_json_report(self.path)

    def test_deeply_nested_report_rejected(self):
        nested = 'x'
        for _ in range(40):
            nested = [nested]
        self.write_record({**self.record, 'extra': nested})
        with self.assertRaisesRegex(ValueError, 'nesting'):
            load_json_report(self.path)

    def test_history_skips_corrupt_report_and_retains_valid(self):
        self.write_record({**self.record, 'diagnosis': 123})
        other = create_investigation('quick')
        save_json_report(other, self.root)
        records, errors = list_investigations(self.root)
        self.assertEqual(records, [other])
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]['file'], self.path.name)

    def test_private_report_roundtrip(self):
        record = create_private_report(create_investigation('full', system={
            'os': 'Linux', 'environment': 'WSL', 'hostname': 'PRIVATE-HOST'},
            configuration={'system_dns_servers': ['10.255.255.254'], 'system_dns_configured': True}))
        saved = save_json_report(record, self.root)
        self.assertEqual(load_json_report(saved), record)
        for save in (save_text_report, save_html_report):
            content = save(record, self.root).read_text(encoding='utf-8')
            self.assertNotIn('PRIVATE-HOST', content)
            self.assertNotIn('10.255.255.254', content)

    def test_legacy_schema_without_optional_fields(self):
        record = {key: self.record[key] for key in ('schema_version', 'investigation_id', 'created_at',
                                                     'faultline_version', 'mode')}
        self.write_record(record)
        self.assertEqual(load_json_report(self.path), record)


if __name__ == '__main__':
    unittest.main()

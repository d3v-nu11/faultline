import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from cli import VERSION
from history import get_investigation, list_investigations
from investigation import create_investigation
from reporting import (REPORT_DIRECTORY, get_report_directory,
                       save_json_report, save_text_report, save_html_report)
from tools.build_portable import build, MODULES


class TestPortable(unittest.TestCase):
    def test_source_default(self):
        with patch.dict(os.environ, {'FAULTLINE_REPORT_DIR': ''}):
            self.assertEqual(get_report_directory(), REPORT_DIRECTORY)

    def test_shared_override_for_writes_and_history(self):
        with TemporaryDirectory() as temp, patch.dict(os.environ, {'FAULTLINE_REPORT_DIR': temp}):
            record = create_investigation('quick')
            for save in (save_json_report, save_text_report, save_html_report):
                self.assertEqual(save(record).parent, Path(temp).resolve())
            self.assertEqual(get_investigation(record['investigation_id']), record)
            self.assertEqual(list_investigations(), ([record], []))

    def test_explicit_directory_wins(self):
        with TemporaryDirectory() as first, TemporaryDirectory() as second:
            with patch.dict(os.environ, {'FAULTLINE_REPORT_DIR': first}):
                path = save_json_report(create_investigation('quick'), second)
                self.assertEqual(path.parent, Path(second))

    def test_portable_smoke(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            archive = build(root / 'faultline.pyz')
            with ZipFile(archive) as package:
                self.assertEqual(set(package.namelist()),
                                 {'LICENSE', '__main__.py', 'faultline/', *(f'faultline/{m}.py' for m in (*MODULES, '__init__', '__main__'))})
                self.assertEqual(package.read('LICENSE'),
                                 (Path(__file__).resolve().parents[1] / 'LICENSE').read_bytes())
            env = {**os.environ, 'FAULTLINE_REPORT_DIR': str(root / 'reports')}
            for args, expected in ((['--version'], f'Faultline v{VERSION}'),
                                   (['--help'], '--private'),
                                   (['--history'], 'Investigations found: 0')):
                result = subprocess.run([sys.executable, str(archive), *args],
                                        cwd=root, env=env, capture_output=True,
                                        text=True, timeout=15, check=True)
                self.assertIn(expected, result.stdout)
            with self.assertRaises(FileExistsError):
                build(archive)

    def test_archive_default_directory(self):
        with TemporaryDirectory() as temp, patch.dict(os.environ, {'FAULTLINE_REPORT_DIR': ''}):
            archive = Path(temp) / 'faultline.pyz'
            archive.touch()
            with patch('reporting.__file__', str(archive / 'faultline' / 'reporting.py')):
                self.assertEqual(get_report_directory(), Path.home() / '.faultline' / 'reports')


if __name__ == '__main__':
    unittest.main()

import os
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cli
import main
import reporting
from faultline import cli as package_cli, main as package_main
from faultline import reporting as package_reporting
from tools.build_portable import MODULES

ROOT = Path(__file__).resolve().parents[1]


class TestPackaging(unittest.TestCase):
    def test_legacy_imports_are_aliases(self):
        self.assertIs(cli, package_cli)
        self.assertIs(main, package_main)
        self.assertIs(reporting, package_reporting)

    def test_package_contains_portable_modules(self):
        self.assertEqual(
            {p.stem for p in (ROOT / "faultline").glob("*.py")},
            set(MODULES) | {"__init__", "__main__"},
        )

    def test_metadata(self):
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(metadata["project"]["scripts"]["faultline"], "faultline.main:main")
        self.assertEqual(metadata["project"]["dependencies"], [])
        self.assertEqual(metadata["tool"]["setuptools"]["packages"], ["faultline"])

    def test_source_report_directory(self):
        with patch.dict(os.environ, {"FAULTLINE_REPORT_DIR": ""}):
            self.assertEqual(reporting.get_report_directory(), ROOT / "reports")

    def test_installed_report_directory(self):
        with TemporaryDirectory() as temp, patch.dict(os.environ, {"FAULTLINE_REPORT_DIR": ""}):
            with patch.object(reporting, "__file__", str(Path(temp) / "faultline" / "reporting.py")):
                self.assertEqual(reporting.get_report_directory(), Path.home() / ".faultline" / "reports")

    def test_module_invocation_outside_checkout(self):
        with TemporaryDirectory() as temp:
            env = {**os.environ, "PYTHONPATH": str(ROOT), "FAULTLINE_REPORT_DIR": str(Path(temp) / "reports")}
            result = subprocess.run([sys.executable, "-m", "faultline", "--version"], cwd=temp,
                                    env=env, capture_output=True, text=True, timeout=15, check=True)
            self.assertIn(f"Faultline v{cli.VERSION}", result.stdout)


if __name__ == "__main__":
    unittest.main()

import unittest
import json

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stderr
from io import StringIO

from investigation import create_investigation
from reporting import (
    save_json_report,
    load_json_report,
    save_text_report,
    save_html_report,
    generate_text_report,
    generate_html_report
)
from privacy import create_private_report
from history import list_investigations, get_investigation
from comparison import compare_investigations
from cli import parse_arguments


def sample_record():
    return create_investigation(
        "full",
        system={
            "os": "Windows",
            "hostname": "SECRET-PC",
            "ip_address": "192.168.50.20"
        },
        configuration={
            "adapter_name": "SECRET-ADAPTER",
            "dhcp_enabled": True
        },
        connectivity={
            "dns_resolution": True,
            "external_tcp": True
        },
        performance={
            "Cloudflare": {
                "target": "1.1.1.1",
                "sent": 5,
                "received": 5,
                "packet_loss": 0,
                "average": 10.0
            }
        },
        route={
            "reached": True,
            "hops": [
                {"address": "192.168.50.1"}
            ]
        },
        diagnosis={
            "classification": "No faults detected",
            "confidence": "Strong supporting evidence",
            "evidence": ["SECRET-PC is reachable"]
        }
    )


class TestInvestigation(unittest.TestCase):

    def test_unique_identifiers(self):
        first = sample_record()
        second = sample_record()

        self.assertNotEqual(
            first["investigation_id"],
            second["investigation_id"]
        )

    def test_independent_record(self):
        system = {"hostname": "Original"}

        record = create_investigation(
            "full", system=system
        )

        system["hostname"] = "Changed"

        self.assertEqual(
            record["system"]["hostname"], "Original"
        )

    def test_schema_and_timestamp(self):
        record = sample_record()

        self.assertEqual(record["schema_version"], 1)
        self.assertTrue(
            record["created_at"].endswith("+00:00")
        )


class TestReporting(unittest.TestCase):

    def test_json_roundtrip(self):
        with TemporaryDirectory() as directory:
            record = sample_record()
            path = save_json_report(record, directory)

            self.assertEqual(
                load_json_report(path), record
            )

    def test_overwrite_prevention(self):
        with TemporaryDirectory() as directory:
            record = sample_record()

            for save in (
                save_json_report,
                save_text_report,
                save_html_report
            ):
                with self.subTest(format=save.__name__):
                    path = save(record, directory)
                    original = path.read_bytes()

                    with self.assertRaises(FileExistsError):
                        save(record, directory)

                    self.assertEqual(
                        path.read_bytes(), original
                    )

    def test_invalid_identifier(self):
        record = sample_record()
        record["investigation_id"] = "../invalid"

        with TemporaryDirectory() as directory:
            for save in (
                save_json_report,
                save_text_report,
                save_html_report
            ):
                with self.subTest(format=save.__name__):
                    with self.assertRaises(ValueError):
                        save(record, directory)

    def test_unsupported_schema(self):
        record = sample_record()
        record["schema_version"] = 999

        with TemporaryDirectory() as directory:
            path = save_json_report(record, directory)

            with self.assertRaises(ValueError):
                load_json_report(path)

    def test_malformed_json(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "broken.json"

            path.write_text(
                "{invalid json",
                encoding="utf-8"
            )

            with self.assertRaises(ValueError):
                load_json_report(path)

    def test_text_report_privacy_marker(self):
        record = create_private_report(sample_record())

        output = generate_text_report(record)

        self.assertIn("Privacy mode: Enabled", output)
        self.assertIn("DIAGNOSTIC ASSESSMENT", output)

    def test_html_injection_protection(self):
        record = create_private_report(sample_record())

        payload = "<script>alert('test')</script>"

        record["diagnosis"]["evidence"] = [payload]

        output = generate_html_report(record)

        self.assertNotIn(payload, output)
        self.assertIn("&lt;script&gt;", output)
        self.assertIn("Privacy mode: Enabled", output)


class TestPrivacy(unittest.TestCase):

    def test_sensitive_information_removed(self):
        private = create_private_report(sample_record())

        outputs = [
            json.dumps(private),
            generate_text_report(private),
            generate_html_report(private)
        ]

        sensitive = [
            "SECRET-PC",
            "SECRET-ADAPTER",
            "192.168.50.20",
            "192.168.50.1"
        ]

        for output in outputs:
            for value in sensitive:
                with self.subTest(value=value):
                    self.assertNotIn(value, output)

            self.assertIn("1.1.1.1", output)

        self.assertTrue(private["privacy_mode"])

    def test_original_preserved(self):
        original = sample_record()
        snapshot = deepcopy(original)

        create_private_report(original)

        self.assertEqual(original, snapshot)

    def test_unknown_target_removed(self):
        record = sample_record()

        record["performance"]["PrivateServer"] = {
            "target": "192.168.50.100",
            "average": 2
        }

        private = create_private_report(record)

        self.assertNotIn(
            "PrivateServer",
            private["performance"]
        )


class TestHistory(unittest.TestCase):

    def test_newest_first(self):
        older = sample_record()
        newer = sample_record()

        older["created_at"] = "2026-01-01T10:00:00+00:00"
        newer["created_at"] = "2026-01-02T10:00:00+00:00"

        with TemporaryDirectory() as directory:
            save_json_report(older, directory)
            save_json_report(newer, directory)

            records, errors = list_investigations(directory)

            self.assertEqual(records[0], newer)
            self.assertEqual(records[1], older)
            self.assertEqual(errors, [])

    def test_corrupted_report_skipped(self):
        with TemporaryDirectory() as directory:
            save_json_report(sample_record(), directory)

            path = Path(directory) / "broken.json"
            path.write_text("invalid", encoding="utf-8")

            records, errors = list_investigations(directory)

            self.assertEqual(len(records), 1)
            self.assertEqual(len(errors), 1)

    def test_individual_retrieval(self):
        record = sample_record()

        with TemporaryDirectory() as directory:
            save_json_report(record, directory)

            retrieved = get_investigation(
                record["investigation_id"], directory
            )

            self.assertEqual(retrieved, record)

    def test_invalid_timestamp(self):
        record = sample_record()
        record["created_at"] = "2026-01-01T10:00:00"

        with TemporaryDirectory() as directory:
            save_json_report(record, directory)

            records, errors = list_investigations(directory)

            self.assertEqual(records, [])
            self.assertEqual(len(errors), 1)


class TestComparison(unittest.TestCase):

    def test_performance_changes(self):
        previous = sample_record()
        current = sample_record()

        current["performance"]["Cloudflare"]["average"] = 45
        current["performance"]["Cloudflare"]["packet_loss"] = 20

        result = compare_investigations(previous, current)

        changes = {
            item["metric"]: item["difference"]
            for item in result["performance_changes"]
        }

        self.assertEqual(changes["average"], 35)
        self.assertEqual(changes["packet_loss"], 20)

    def test_destination_mismatch(self):
        previous = sample_record()
        current = sample_record()

        current["performance"]["Cloudflare"]["target"] = "8.8.8.8"

        result = compare_investigations(previous, current)

        self.assertEqual(result["performance_changes"], [])

        self.assertTrue(
            any(
                "do not match" in note
                for note in result["limitations"]
            )
        )

    def test_missing_measurements(self):
        previous = sample_record()
        current = sample_record()

        current["performance"] = None

        result = compare_investigations(previous, current)

        self.assertEqual(result["performance_changes"], [])
        self.assertTrue(result["limitations"])

    def test_privacy_limitation(self):
        previous = sample_record()
        current = create_private_report(sample_record())

        result = compare_investigations(previous, current)

        self.assertIn(
            "Privacy redaction may limit comparison.",
            result["limitations"]
        )


class TestReportingCLI(unittest.TestCase):

    def test_export_arguments(self):
        args = parse_arguments([
            "--full", "--export", "all", "--private"
        ])

        self.assertEqual(args.export, "all")
        self.assertTrue(args.private)

    def test_history_save_conflict(self):
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                parse_arguments(["--history", "--save"])

    def test_private_requires_export(self):
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                parse_arguments(["--private"])


if __name__ == "__main__":
    unittest.main()
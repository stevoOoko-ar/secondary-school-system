import csv
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

from services.reports_service import emis_form_a, export_csv, kcse_entry_list


class ComplianceReportServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = MagicMock()
        self.cursor = MagicMock()
        get_connection_patch = patch("services.reports_service.get_connection")
        self.addCleanup(get_connection_patch.stop)
        self.get_connection = get_connection_patch.start()
        self.get_connection.return_value.__enter__.return_value = self.connection
        self.connection.cursor.return_value.__enter__.return_value = self.cursor

    @patch.dict(os.environ, {"SCHOOL_NAME": "North School", "SCHOOL_TSC_NUMBER": "TSC-123"})
    def test_emis_form_a_maps_counts_and_school_identity(self):
        self.cursor.fetchone.return_value = (12, 340, 170, 170, 100, 220, 20, 34.0)

        report = emis_form_a(2026)

        self.assertEqual(report, {
            "academicYear": 2026,
            "schoolName": "North School",
            "tscNumber": "TSC-123",
            "staffCount": 12,
            "totalStudents": 340,
            "maleStudents": 170,
            "femaleStudents": 170,
            "boarderStudents": 100,
            "dayStudents": 220,
            "commuterStudents": 20,
            "averageClassSize": 34.0,
            "infrastructureDetails": "",
        })
        self.assertIn("from emis_student_counts_by_year", self.cursor.execute.call_args.args[0])
        self.assertEqual(self.cursor.execute.call_args.args[1], (2026,))

    @patch.dict(os.environ, {"SCHOOL_NAME": "North School", "SCHOOL_TSC_NUMBER": "TSC-123"})
    def test_kcse_entry_list_returns_metadata_even_when_no_candidates(self):
        self.cursor.fetchall.return_value = []
        self.cursor.fetchone.return_value = (2026,)

        report = kcse_entry_list(2026)

        self.assertEqual(report, {
            "academicYear": 2026,
            "schoolName": "North School",
            "tscNumber": "TSC-123",
            "candidates": [],
        })
        self.assertIn(
            "from kcse_entry_candidates",
            self.cursor.execute.call_args_list[0].args[0],
        )
        self.assertEqual(self.cursor.execute.call_args_list[0].args[1], (2026,))

    @patch.dict(os.environ, {"SCHOOL_NAME": "North School", "SCHOOL_TSC_NUMBER": "TSC-123"})
    def test_kcse_entry_list_rejects_an_unconfigured_year_without_candidates(self):
        self.cursor.fetchall.return_value = []
        self.cursor.fetchone.return_value = None

        with self.assertRaisesRegex(ValueError, "Academic year 2040 is not configured"):
            kcse_entry_list(2040)

    @patch.dict(os.environ, {"SCHOOL_NAME": "North School", "SCHOOL_TSC_NUMBER": "TSC-123"})
    def test_kcse_entry_list_maps_candidate_fields(self):
        self.cursor.fetchall.return_value = [
            ("ADM-7", "Asha", "Kimani", date(2010, 3, 14), "female",
             "12345678", "KEMIS-7", 4, "East"),
        ]

        report = kcse_entry_list(2026)

        self.assertEqual(report["candidates"], [{
            "admissionNumber": "ADM-7",
            "firstName": "Asha",
            "lastName": "Kimani",
            "dateOfBirth": date(2010, 3, 14),
            "gender": "female",
            "nationalId": "12345678",
            "kemisNumber": "KEMIS-7",
            "formLevel": 4,
            "streamName": "East",
        }])

    def test_csv_export_neutralizes_spreadsheet_formulas(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.csv"

            export_csv(path, ["Name"], [["=1+1"], ["Asha"]])

            with path.open(newline="", encoding="utf-8") as report:
                rows = list(csv.reader(report))
        self.assertEqual(rows, [["Name"], ["'=1+1"], ["Asha"]])


if __name__ == "__main__":
    unittest.main()

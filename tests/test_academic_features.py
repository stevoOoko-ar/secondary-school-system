import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

from services.attendance_service import (
    _validate_attendance,
    get_monthly_attendance_report,
    get_term_attendance_report,
    record_attendance,
    record_class_attendance_sheet,
    record_conduct_grade,
)
from services.enrollment_service import enroll_student
from services.grading_service import _validate_range, add_grading_scale
from services.result_service import (
    _recalculate_exam_aggregates,
    _validate_components,
    calculate_kcse_aggregate,
    update_result,
    validate_marks,
)


class AcademicFeatureValidationTests(unittest.TestCase):
    def test_components_require_ca_and_exam_and_calculate_weighted_total(self):
        components, mark = _validate_components(
            [
                {
                    "component_type": "CA",
                    "label": "Assignments",
                    "score": "20",
                    "maximum_score": "30",
                },
                {
                    "component_type": "Test",
                    "label": "Quiz",
                    "score": "10",
                    "maximum_score": "20",
                },
                {
                    "component_type": "Exam",
                    "label": "Final",
                    "score": "40",
                    "maximum_score": "50",
                },
            ]
        )

        self.assertEqual(mark, Decimal("70.00"))
        self.assertEqual(len(components), 3)

    def test_components_reject_out_of_range_scores_and_missing_exam(self):
        with self.assertRaisesRegex(ValueError, "score <= maximum"):
            _validate_components(
                [
                    {
                        "component_type": "CA",
                        "label": "CA",
                        "score": 11,
                        "maximum_score": 10,
                    },
                    {
                        "component_type": "Exam",
                        "label": "Final",
                        "score": 10,
                        "maximum_score": 10,
                    },
                ]
            )
        with self.assertRaisesRegex(ValueError, "include at least one CA and one Exam"):
            _validate_components(
                [
                    {
                        "component_type": "CA",
                        "label": "CA",
                        "score": 5,
                        "maximum_score": 10,
                    }
                ]
            )

    def test_marks_reject_nan_and_infinity(self):
        for mark in ("NaN", "Infinity", float("-inf")):
            with self.subTest(mark=mark), self.assertRaises(ValueError):
                validate_marks(mark)

    def test_kcse_aggregate_uses_best_seven_and_waits_for_complete_candidate(self):
        aggregate, division = calculate_kcse_aggregate(
            ["A", "A-", "B+", "B", "B-", "C+", "C", "F"]
        )

        self.assertEqual(aggregate, Decimal("35"))
        self.assertEqual(division, "III")
        self.assertEqual(calculate_kcse_aggregate(["A"] * 6), (Decimal("48"), "NULL"))

    def test_kcse_division_boundaries(self):
        cases = [
            (["A"] * 7, "I"),
            (["B+"] * 7, "II"),
            (["B"] * 7, "III"),
            (["B-"] * 7, "IV"),
            (["C"] * 7, "E"),
            (["D"] * 7, "E"),
        ]
        for grades, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(calculate_kcse_aggregate(grades)[1], expected)

    def test_kcse_aggregate_rejects_grades_outside_the_configured_scale(self):
        with self.assertRaisesRegex(ValueError, "unsupported grades: C-"):
            calculate_kcse_aggregate(["C-"])

    def test_kcse_result_save_recalculates_aggregates_and_positions(self):
        cursor = MagicMock()
        cursor.fetchone.return_value = ("KCSE", 2026, 3)
        cursor.fetchall.return_value = [
            (1, Decimal("90"), "A", 10, 4),
            (1, Decimal("90"), "A", 10, 4),
            (1, Decimal("90"), "A", 10, 4),
            (1, Decimal("90"), "A", 10, 4),
            (1, Decimal("90"), "A", 10, 4),
            (1, Decimal("90"), "A", 10, 4),
            (1, Decimal("90"), "A", 10, 4),
            (2, Decimal("65"), "B", 20, 4),
            (2, Decimal("65"), "B", 20, 4),
            (2, Decimal("65"), "B", 20, 4),
            (2, Decimal("65"), "B", 20, 4),
            (2, Decimal("65"), "B", 20, 4),
            (2, Decimal("65"), "B", 20, 4),
            (2, Decimal("65"), "B", 20, 4),
        ]

        _recalculate_exam_aggregates(cursor, 12)

        updates = cursor.executemany.call_args.args[1]
        self.assertEqual(updates[0], (Decimal("56"), "I", 1, 1, 12, 1))
        self.assertEqual(updates[1], (Decimal("35"), "III", 1, 2, 12, 2))

    def test_attendance_requires_a_valid_status_and_nonnegative_period(self):
        with self.assertRaisesRegex(ValueError, "Status must be"):
            _validate_attendance("Unknown", 0)
        with self.assertRaisesRegex(ValueError, "Period number"):
            _validate_attendance("Present", -1)

    def test_attendance_reason_and_term_are_saved_with_the_record(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.side_effect = [(1,), (41,)]
        with patch("services.attendance_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            attendance_id = record_attendance(
                7, date(2026, 4, 3), "Absent", 2, 0, "  Sick  ", 2026, 1
            )

        self.assertEqual(attendance_id, 41)
        self.assertEqual(
            cursor.execute.call_args_list[1].args[1],
            (7, 2, date(2026, 4, 3), 0, "Absent", "Sick", 2026, 1),
        )

    def test_monthly_report_rejects_invalid_month_before_database_access(self):
        with patch("services.attendance_service.get_connection") as get_connection:
            with self.assertRaisesRegex(ValueError, "Month must"):
                get_monthly_attendance_report(1, 2026, 1, 13)
            get_connection.assert_not_called()

    def test_term_report_rejects_invalid_term_before_database_access(self):
        with patch("services.attendance_service.get_connection") as get_connection:
            with self.assertRaisesRegex(ValueError, "Term must"):
                get_term_attendance_report(1, 2026, 4)
            get_connection.assert_not_called()

    def test_conduct_grade_requires_a_supported_grade_before_database_access(self):
        with patch("services.attendance_service.get_connection") as get_connection:
            with self.assertRaisesRegex(ValueError, "grade must be A, B, C, D, or E"):
                record_conduct_grade(7, 2026, 1, "F")
            get_connection.assert_not_called()

    def test_conduct_grade_upserts_after_form_teacher_enrollment_check(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.side_effect = [(1,), (42,)]
        with patch("services.attendance_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            grade_id = record_conduct_grade(7, 2026, 2, "B", "  Helpful  ")

        self.assertEqual(grade_id, 42)
        self.assertEqual(cursor.execute.call_count, 2)
        self.assertEqual(cursor.execute.call_args.args[1], (7, 2026, 2, "B", "Helpful"))

    def test_enrollment_rejects_invalid_term_before_database_access(self):
        with patch("services.enrollment_service.get_connection") as get_connection:
            with self.assertRaisesRegex(ValueError, "Term must"):
                enroll_student(1, 1, 2026, 4)
            get_connection.assert_not_called()

    def test_grading_range_validation_rejects_out_of_bounds(self):
        with self.assertRaisesRegex(ValueError, "0 <= minimum"):
            _validate_range(-1, 50, "F", "Fail")

    def test_overlapping_grading_rule_is_not_inserted(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.return_value = (1,)
        with patch("services.grading_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            with self.assertRaisesRegex(ValueError, "may not overlap"):
                add_grading_scale(70, 80, "B", "Good")
        self.assertEqual(cursor.execute.call_count, 1)

    def test_simple_mark_update_does_not_discard_detailed_components(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.side_effect = [(1,), (1,)]
        with patch("services.result_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            with self.assertRaisesRegex(ValueError, "updated through their assessment components"):
                update_result(1, 75)
        self.assertEqual(cursor.execute.call_count, 2)

    def test_attendance_sheet_requires_every_enrolled_student(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchall.return_value = [(1,), (2,)]
        with patch("services.attendance_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            with self.assertRaisesRegex(ValueError, "include every student"):
                record_class_attendance_sheet(
                    4,
                    2026,
                    1,
                    "2026-03-01",
                    [{"student_id": 1, "status": "Present"}],
                )
        cursor.executemany.assert_not_called()


if __name__ == "__main__":
    unittest.main()

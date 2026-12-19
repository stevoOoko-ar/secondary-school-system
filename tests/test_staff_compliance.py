import unittest
from unittest.mock import MagicMock, patch

from services.allocation_service import (
    assign_class_subject,
    assign_class_teacher,
    assign_subject,
)
from services.teacher_service import (
    qualification_matches_subject,
    register_teacher,
)


class StaffComplianceTests(unittest.TestCase):
    def test_science_qualification_matches_physics_but_unrelated_qualification_does_not(self):
        self.assertTrue(qualification_matches_subject("B.Ed. Science", "Physics"))
        self.assertTrue(
            qualification_matches_subject("B.Ed. Mathematics", "Mathematics")
        )
        self.assertFalse(
            qualification_matches_subject("B.Ed. Mathematics", "Physics")
        )

    def test_teacher_registration_requires_tsc_number_before_database_access(self):
        with patch("services.teacher_service.get_connection") as get_connection:
            with self.assertRaisesRegex(ValueError, "TSC number is required"):
                register_teacher(
                    "EMP-1", "Asha", "Kimani", None, None, "2024-01-01", " ", "B.Ed. Physics"
                )
            get_connection.assert_not_called()

    @patch("services.teacher_service.get_connection")
    def test_teacher_registration_persists_tsc_and_qualification(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = (17,)

        teacher_id = register_teacher(
            "EMP-1", "Asha", "Kimani", None, None, "2024-01-01",
            "  TSC-123  ", "  B.Ed. Physics  ",
        )

        self.assertEqual(teacher_id, 17)
        self.assertIn("ts_number, qualification", cursor.execute.call_args.args[0])
        self.assertEqual(
            cursor.execute.call_args.args[1][1:3], ("TSC-123", "B.Ed. Physics")
        )

    @patch("services.allocation_service.get_connection")
    def test_subject_assignment_rejects_a_mismatched_qualification(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchall.return_value = [("Physics", "B.Ed. Mathematics", None)]

        with self.assertRaisesRegex(ValueError, "qualification must include Physics"):
            assign_subject(4, 9)

        self.assertEqual(cursor.execute.call_count, 1)

    @patch("services.allocation_service.get_connection")
    def test_class_subject_assignment_saves_weekly_periods(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchall.return_value = [("Physics", "B.Ed. Science", None)]
        cursor.fetchone.return_value = (22,)

        allocation_id = assign_class_subject(3, 9, 4, 2026, 1, 5)

        self.assertEqual(allocation_id, 22)
        self.assertIn("weekly_periods", cursor.execute.call_args.args[0])
        self.assertEqual(cursor.execute.call_args.args[1], (3, 9, 4, 2026, 1, 5))

    @patch("services.allocation_service.get_connection")
    def test_form_teacher_assignment_marks_the_assignment(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = (3,)

        assign_class_teacher(3, 4, 2026, 1)

        self.assertIn("is_form_teacher", cursor.execute.call_args.args[0])
        self.assertIn("values (%s, %s, %s, %s, true)", cursor.execute.call_args.args[0])


if __name__ == "__main__":
    unittest.main()

import datetime
import unittest
from unittest.mock import MagicMock, patch

from services import student_service


class StudentIdentityTests(unittest.TestCase):
    def test_registration_rejects_invalid_national_id_before_database_access(self):
        with patch("services.student_service.get_connection") as get_connection:
            for national_id in ("123456", "1234567890123456", "1234abcd"):
                with self.subTest(national_id=national_id):
                    with self.assertRaisesRegex(ValueError, "7 to 15 digits"):
                        student_service.register_student(
                            "ADM-1", "Amina", "Otieno", datetime.date(2010, 3, 14),
                            "female", national_id=national_id,
                        )
            get_connection.assert_not_called()

    def test_registration_persists_identity_and_demographic_fields(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.return_value = (12,)
        with patch("services.student_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            student_id = student_service.register_student(
                "ADM-12", "Amina", "Otieno", datetime.date(2010, 3, 14),
                "female", national_id="12345678", kemis_number="KEMIS-12",
                boarder_status="Boarder", blood_group="O+", home_county="Kisumu",
                home_subcounty="Kisumu Central",
            )

        self.assertEqual(student_id, 12)
        self.assertEqual(cursor.execute.call_args.args[1][-6:], (
            "12345678", "KEMIS-12", "Boarder", "O+", "Kisumu", "Kisumu Central"
        ))

    def test_search_applies_boarder_filter_to_all_text_matches(self):
        connection = MagicMock()
        cursor = MagicMock()
        with patch("services.student_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            student_service.search_students("Amina", "Boarder")

        query = cursor.execute.call_args.args[0]
        self.assertIn("or status ilike %s)", query)
        self.assertIn("and (%s is null or boarder_status = %s)", query)
        self.assertEqual(cursor.execute.call_args.args[1][-2:], ("Boarder", "Boarder"))

    def test_search_rejects_unknown_boarder_filter(self):
        with patch("services.student_service.get_connection") as get_connection:
            with self.assertRaisesRegex(ValueError, "Invalid boarder status"):
                student_service.search_students("", "Hostel")
            get_connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()

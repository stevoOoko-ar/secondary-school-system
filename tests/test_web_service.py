import unittest
from unittest.mock import MagicMock, patch

from services.web_service import get_management_data


class WebServiceTests(unittest.TestCase):
    @patch("services.web_service.get_connection")
    def test_management_data_maps_term_bursary_and_mpesa_fields(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchall.side_effect = [
            [(9, 2026, 2, "Tuition", 15000, 15000, 10000)],
            [(31, 5, 9, 15000, 2500, "County", "Government", "2026-03-01")],
            [(55, 31, 1000, "M-Pesa", "PAY-1", "QAB123", "2026-03-02T00:00:00+00:00")],
        ]

        data = get_management_data(["feeStructures", "feeAssessments", "payments"])

        self.assertEqual(data["feeStructures"][0]["term"], 2)
        self.assertEqual(data["feeStructures"][0]["boarderFee"], 15000)
        self.assertEqual(data["feeAssessments"][0]["bursaryAmount"], 2500)
        self.assertEqual(data["payments"][0]["mpesaReceiptNumber"], "QAB123")

    @patch("services.web_service.get_connection")
    def test_management_data_includes_staff_compliance_and_allocation_fields(
        self, get_connection
    ):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchall.side_effect = [
            [(4, "EMP-4", "TSC-4", "B.Ed. Physics", "Asha", "Kimani",
              None, None, "2024-01-01", True)],
            [(12, 3, 9, 4, 2026, 1, 5, 2, "North", "PHY", "Physics", "Asha", "Kimani")],
            [(3, 4, 2026, 1, True, 2, "North", "Asha", "Kimani")],
        ]

        data = get_management_data(["teachers", "classSubjects", "classTeachers"])

        self.assertEqual(data["teachers"][0]["tsNumber"], "TSC-4")
        self.assertEqual(data["teachers"][0]["qualification"], "B.Ed. Physics")
        self.assertEqual(data["classSubjects"][0]["weeklyPeriods"], 5)
        self.assertTrue(data["classTeachers"][0]["isFormTeacher"])

    @patch("services.web_service.get_connection")
    def test_management_data_maps_database_rows_to_frontend_records(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchall.side_effect = [
            [(7, "ADM-7", "Amina", "Otieno", "2010-03-14", "female", "Active", None, None, None, None, "12345678", "KEMIS-7", "Boarder", "O+", "Kisumu", "Kisumu Central")],
            [],
            [(7, 9, "Mother", True, "Email", True)],
            *[[] for _ in range(18)],
        ]

        data = get_management_data()

        self.assertEqual(
            data["students"],
            [{
                "id": 7,
                "admissionNumber": "ADM-7",
                "firstName": "Amina",
                "lastName": "Otieno",
                "dateOfBirth": "2010-03-14",
                "gender": "female",
                "status": "Active",
                "address": None,
                "phoneNumber": None,
                "email": None,
                "medicalNotes": None,
                "nationalId": "12345678",
                "kemisNumber": "KEMIS-7",
                "boarderStatus": "Boarder",
                "bloodGroup": "O+",
                "homeCounty": "Kisumu",
                "homeSubcounty": "Kisumu Central",
            }],
        )
        self.assertEqual(
            data["guardianLinks"],
            [{
                "studentId": 7,
                "guardianId": 9,
                "relationship": "Mother",
                "isPrimary": True,
                "communicationPreference": "Email",
                "resultsNotificationsOptIn": True,
            }],
        )
        self.assertEqual(data["classes"], [])
        self.assertEqual(cursor.execute.call_count, 21)
        self.assertIn("from student_guardians", cursor.execute.call_args_list[2].args[0])
        self.assertIn("select student_id, guardian_id", cursor.execute.call_args_list[2].args[0])


if __name__ == "__main__":
    unittest.main()

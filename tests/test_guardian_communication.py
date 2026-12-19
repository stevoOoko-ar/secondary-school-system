import unittest
from unittest.mock import MagicMock, patch

from services import guardian_service


class GuardianCommunicationTests(unittest.TestCase):
    def test_link_persists_the_selected_communication_preference(self):
        connection = MagicMock()
        cursor = MagicMock()
        with patch("services.guardian_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            guardian_service.link_guardian(7, 12, "Mother", True, "Email")

        self.assertIn("communication_preference", cursor.execute.call_args.args[0])
        self.assertEqual(
            cursor.execute.call_args.args[1],
            (7, 12, "Mother", True, "Email", False),
        )

    def test_link_rejects_unsupported_preference_before_database_access(self):
        with patch("services.guardian_service.get_connection") as get_connection:
            with self.assertRaisesRegex(ValueError, "SMS, Email, or Both"):
                guardian_service.link_guardian(7, 12, "Mother", False, "Phone")
            get_connection.assert_not_called()

    def test_student_contact_query_includes_preference(self):
        connection = MagicMock()
        cursor = MagicMock()
        with patch("services.guardian_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            guardian_service.get_student_guardians(7)

        query = cursor.execute.call_args.args[0]
        self.assertIn("sg.communication_preference", query)
        self.assertIn("sg.results_notifications_opt_in", query)
        self.assertEqual(cursor.execute.call_args.args[1], (7,))

    def test_explicit_results_notification_opt_in_is_persisted(self):
        connection = MagicMock()
        cursor = MagicMock()
        with patch("services.guardian_service.get_connection") as get_connection:
            get_connection.return_value.__enter__.return_value = connection
            connection.cursor.return_value.__enter__.return_value = cursor
            guardian_service.link_guardian(7, 12, "Mother", True, "Both", True)

        self.assertIn("results_notifications_opt_in", cursor.execute.call_args.args[0])
        self.assertEqual(
            cursor.execute.call_args.args[1],
            (7, 12, "Mother", True, "Both", True),
        )

    def test_notification_opt_in_update_rejects_non_boolean_values(self):
        with patch("services.guardian_service.get_connection") as get_connection:
            with self.assertRaisesRegex(ValueError, "true or false"):
                guardian_service.set_results_notification_opt_in(7, 12, "yes")
            get_connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()

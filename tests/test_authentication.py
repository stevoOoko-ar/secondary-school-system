import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from services.authentication_service import authenticate


class AuthenticationLockoutTests(unittest.TestCase):
    @patch("services.authentication_service.get_connection")
    def test_failed_password_updates_attempt_count(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = (
            7,
            "School Admin",
            "invalid$stored",
            4,
            None,
        )

        result = authenticate("admin", "wrong-password")

        self.assertIsNone(result)
        update_params = cursor.execute.call_args_list[1].args[1]
        self.assertEqual(update_params[0], 5)
        self.assertIsInstance(update_params[1], datetime)

    @patch("services.authentication_service.get_connection")
    def test_locked_account_rejects_password_without_verification(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = (
            7,
            "School Admin",
            "salt$digest",
            5,
            datetime.now(timezone.utc) + timedelta(minutes=10),
        )

        result = authenticate("admin", "valid-password")

        self.assertIsNone(result)
        self.assertEqual(cursor.execute.call_count, 1)


if __name__ == "__main__":
    unittest.main()

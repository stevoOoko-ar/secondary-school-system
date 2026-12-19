import unittest
from unittest.mock import MagicMock, patch

from services.class_service import search_classes


class ClassSearchTests(unittest.TestCase):
    @patch("services.class_service.get_connection")
    def test_search_returns_matching_classes_without_adding_trailing_space(self, get_connection):
        expected_classes = [(1, 2, "North")]
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchall.return_value = expected_classes

        results = search_classes("2", "North")

        self.assertEqual(results, expected_classes)
        query_parameters = cursor.execute.call_args.args[1]
        self.assertEqual(query_parameters, ("2", "2", "North", "%North%"))


if __name__ == "__main__":
    unittest.main()

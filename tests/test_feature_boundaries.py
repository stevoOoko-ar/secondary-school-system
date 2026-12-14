import unittest
from services.result_service import validate_marks


class ResultValidationTests(unittest.TestCase):
    def test_marks_accept_valid_range(self):
        self.assertEqual(validate_marks("75.5"), 75.5)

    def test_marks_reject_out_of_range_values(self):
        with self.assertRaises(ValueError):
            validate_marks(-1)
        with self.assertRaises(ValueError):
            validate_marks(101)


if __name__ == "__main__":
    unittest.main()

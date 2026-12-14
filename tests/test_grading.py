import unittest

from services.grading_service import calculate_average, get_grade


class GradingTests(unittest.TestCase):
    def test_demonstration_grade_boundaries(self):
        self.assertEqual(get_grade(80), "A")
        self.assertEqual(get_grade(50), "C")
        self.assertEqual(get_grade(20), "E")

    def test_average_calculation(self):
        self.assertEqual(calculate_average([80, 60, 40]), 60)
        self.assertEqual(calculate_average([]), 0)

    def test_invalid_mark_is_rejected(self):
        with self.assertRaises(ValueError):
            get_grade(101)


if __name__ == "__main__":
    unittest.main()

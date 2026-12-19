import unittest
from decimal import Decimal
from unittest.mock import MagicMock, patch

from services.fees_service import (
    assess_fee,
    create_fee_structure,
    get_fee_balance_report,
    record_payment,
)


class FeePaymentTests(unittest.TestCase):
    @patch("services.fees_service.get_connection")
    def test_payment_within_balance_is_recorded(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.side_effect = [
            (Decimal("100.00"), Decimal("0.00")),
            (Decimal("30.00"),),
            (55,),
        ]

        payment_id = record_payment(
            12, Decimal("70.00"), "M-Pesa", "PAY-1", "QAB123"
        )

        self.assertEqual(payment_id, 55)
        self.assertEqual(cursor.execute.call_count, 3)
        insert_params = cursor.execute.call_args_list[2].args[1]
        self.assertEqual(insert_params[1], Decimal("70.00"))
        self.assertEqual(insert_params[4], "QAB123")

    @patch("services.fees_service.get_connection")
    def test_payment_over_balance_is_rejected(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.side_effect = [
            (Decimal("100.00"), Decimal("0.00")),
            (Decimal("40.00"),),
        ]

        with self.assertRaisesRegex(ValueError, "remaining balance of 60.00"):
            record_payment(12, Decimal("60.01"), "Cash")

        self.assertEqual(cursor.execute.call_count, 2)

    @patch("services.fees_service.get_connection")
    def test_bursary_is_applied_before_accepting_a_payment(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.side_effect = [
            (Decimal("100.00"), Decimal("25.00")),
            (Decimal("50.00"),),
        ]

        with self.assertRaisesRegex(ValueError, "remaining balance of 25.00"):
            record_payment(12, Decimal("25.01"), "Cash")

        self.assertEqual(cursor.execute.call_count, 2)

    @patch("services.fees_service.get_connection")
    def test_fee_structure_persists_term_and_boarder_day_rates(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = (7,)

        fee_id = create_fee_structure(
            2026,
            "Tuition",
            term=2,
            boarder_fee=Decimal("15000"),
            day_fee=Decimal("10000"),
        )

        self.assertEqual(fee_id, 7)
        self.assertEqual(cursor.execute.call_count, 2)
        self.assertEqual(
            cursor.execute.call_args.args[1],
            (2026, 2, "Tuition", Decimal("15000"), Decimal("15000"), Decimal("10000")),
        )

    @patch("services.fees_service.get_connection")
    def test_assessment_uses_boarding_rate_and_records_bursary(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.side_effect = [
            ("Boarder", Decimal("15000"), Decimal("10000")),
            (31,),
        ]

        assessment_id = assess_fee(
            5,
            9,
            bursary_amount=Decimal("2500"),
            sponsor_name="County",
            bursary_type="Government",
        )

        self.assertEqual(assessment_id, 31)
        self.assertEqual(
            cursor.execute.call_args.args[1],
            (5, 9, Decimal("15000"), Decimal("2500"), "County", "Government"),
        )
        self.assertIn("join enrollments", cursor.execute.call_args_list[0].args[0])

    @patch("services.fees_service.get_connection")
    def test_assessment_requires_enrollment_in_the_fee_term(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = None

        with self.assertRaisesRegex(ValueError, "must be enrolled"):
            assess_fee(5, 9, amount_due=10000)

        self.assertEqual(cursor.execute.call_count, 1)

    @patch("services.fees_service.get_connection")
    def test_fee_balance_report_groups_by_student_year_and_term(self, get_connection):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchall.return_value = [(5, "ADM-5", "Asha", "Kimani", 2026, 2, 15000, 2500, 1000, 11500)]

        report = get_fee_balance_report(5, 2026, 2)

        self.assertEqual(report[0][5], 2)
        self.assertEqual(
            cursor.execute.call_args.args[1], (5, 5, 2026, 2026, 2, 2)
        )

    def test_fee_balance_report_rejects_invalid_term_before_database_access(self):
        with patch("services.fees_service.get_connection") as get_connection:
            with self.assertRaisesRegex(ValueError, "Term must be"):
                get_fee_balance_report(term=4)
            get_connection.assert_not_called()

    def test_negative_payment_is_rejected_before_database_access(self):
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            record_payment(12, Decimal("-1.00"), "Cash")


if __name__ == "__main__":
    unittest.main()
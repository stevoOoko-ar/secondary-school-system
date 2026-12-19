import unittest
from decimal import Decimal
from urllib.parse import parse_qs
from unittest.mock import MagicMock
from unittest.mock import patch

from services import examination_notification_service as notifications


class ExaminationNotificationServiceTests(unittest.TestCase):
    def setUp(self):
        self.report = {
            "studentId": 5,
            "firstName": "Asha",
            "lastName": "Kimani",
            "admissionNumber": "ADM-5",
            "examName": "Term 2 End-Term",
            "academicYear": 2026,
            "term": 2,
            "className": "Form 4 East",
            "subjects": [
                {
                    "subjectName": "English",
                    "marks": Decimal("81.50"),
                    "grade": "A",
                    "remark": "Excellent",
                    "classPosition": 2,
                    "formPosition": 5,
                },
                {
                    "subjectName": "Mathematics",
                    "marks": None,
                    "grade": None,
                    "remark": None,
                    "classPosition": None,
                    "formPosition": None,
                },
            ],
            "recordedCount": 1,
            "totalMarks": Decimal("81.50"),
            "average": Decimal("81.50"),
            "classPosition": 2,
            "formPosition": 5,
        }

    @patch("services.examination_notification_service._send_email")
    @patch("services.examination_notification_service._send_sms")
    @patch("services.examination_notification_service._pdf_report", return_value=b"%PDF-report")
    @patch("services.examination_notification_service.get_student_guardians")
    @patch("services.examination_notification_service._load_student_report")
    def test_sends_only_opted_in_channels_and_attaches_one_pdf_per_email(
        self, load_report, get_guardians, pdf_report, send_sms, send_email
    ):
        load_report.return_value = self.report
        get_guardians.return_value = [
            (1, "Mina", "Kimani", "0712345678", "mina@example.com",
             "Mother", True, "Both", True),
            (2, "Otieno", "Kimani", "0723456789", None,
             "Father", False, "SMS", True),
            (3, "Asha", "Kimani", "0734567890", "asha@example.com",
             "Student", False, "Both", False),
        ]

        result = notifications.send_examination_results(5, 12)

        self.assertEqual((result["sent"], result["failed"]), (3, 0))
        self.assertEqual(send_sms.call_count, 2)
        self.assertEqual(send_email.call_count, 1)
        send_email.assert_called_once_with("mina@example.com", self.report, b"%PDF-report")
        self.assertIn("81.50%", send_sms.call_args_list[0].args[1])
        pdf_report.assert_called_once_with(self.report)

    @patch("services.examination_notification_service._send_sms")
    @patch("services.examination_notification_service.get_student_guardians")
    @patch("services.examination_notification_service._load_student_report")
    def test_refuses_to_send_when_no_guardian_has_opted_in(
        self, load_report, get_guardians, send_sms
    ):
        load_report.return_value = self.report
        get_guardians.return_value = [
            (1, "Mina", "Kimani", "0712345678", "mina@example.com",
             "Mother", True, "Both", False),
        ]

        with self.assertRaisesRegex(ValueError, "No linked guardian has opted in"):
            notifications.send_examination_results(5, 12)

        send_sms.assert_not_called()

    @patch("services.examination_notification_service._send_email")
    @patch("services.examination_notification_service._pdf_report", return_value=b"%PDF-report")
    @patch("services.examination_notification_service.get_student_guardians")
    @patch("services.examination_notification_service._load_student_report")
    def test_reports_missing_email_address_as_a_failed_delivery(
        self, load_report, get_guardians, pdf_report, send_email
    ):
        load_report.return_value = self.report
        get_guardians.return_value = [
            (1, "Mina", "Kimani", "0712345678", None,
             "Mother", True, "Email", True),
        ]

        result = notifications.send_examination_results(5, 12)

        self.assertEqual((result["sent"], result["failed"]), (0, 1))
        self.assertEqual(result["deliveries"][0]["message"], "Guardian has no email address.")
        pdf_report.assert_not_called()
        send_email.assert_not_called()

    def test_pdf_contains_valid_pdf_header(self):
        pdf = notifications._pdf_report(self.report)

        self.assertTrue(pdf.startswith(b"%PDF-"))

    @patch("services.examination_notification_service.get_connection")
    def test_report_loader_includes_all_assigned_subjects_and_pending_marks(
        self, get_connection
    ):
        connection = MagicMock()
        cursor = MagicMock()
        get_connection.return_value.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.side_effect = [
            (5, "Asha", "Kimani", "ADM-5", 12, "Term 2 End-Term", 2026, 2),
            (8, 4, "East"),
        ]
        cursor.fetchall.return_value = [
            (subject_id, f"Subject {subject_id}", Decimal("75"), "B", "Good", 2, 5)
            for subject_id in range(1, 11)
        ] + [(11, "Subject 11", None, None, None, None, None)]

        report = notifications._load_student_report(5, 12)

        self.assertEqual(len(report["subjects"]), 11)
        self.assertEqual(report["recordedCount"], 10)
        pending_subject = next(
            item for item in report["subjects"] if item["subjectName"] == "Subject 11"
        )
        self.assertIsNone(pending_subject["marks"])

    @patch.dict(
        "os.environ",
        {
            "AFRICASTALKING_USERNAME": "sandbox",
            "AFRICASTALKING_API_KEY": "test-key",
            "AFRICASTALKING_ENVIRONMENT": "sandbox",
        },
    )
    @patch("services.examination_notification_service.urlopen")
    def test_sms_uses_sandbox_and_formats_kenyan_numbers(self, urlopen):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = (
            b'{"SMSMessageData":{"Recipients":[{"statusCode":101,"status":"Success"}]}}'
        )
        urlopen.return_value = response

        notifications._send_sms("0712345678", "Results summary")

        request = urlopen.call_args.args[0]
        self.assertIn("sandbox.africastalking.com", request.full_url)
        self.assertEqual(parse_qs(request.data.decode("utf-8"))["to"], ["+254712345678"])
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 20)

    @patch.dict(
        "os.environ",
        {
            "SMTP_HOST": "smtp.example.com",
            "SMTP_PORT": "587",
            "SMTP_USERNAME": "school",
            "SMTP_PASSWORD": "test-password",
            "SMTP_FROM": "results@example.com",
            "SMTP_USE_SSL": "false",
        },
    )
    @patch("services.examination_notification_service.smtplib.SMTP")
    def test_email_uses_tls_and_attaches_the_pdf(self, smtp):
        client = smtp.return_value
        client.__enter__.return_value = client
        client.send_message.return_value = {}

        notifications._send_email("guardian@example.com", self.report, b"%PDF-report")

        client.starttls.assert_called_once()
        message = client.send_message.call_args.args[0]
        self.assertEqual(message["To"], "guardian@example.com")
        attachments = list(message.iter_attachments())
        self.assertEqual(len(attachments), 1)
        self.assertEqual(attachments[0].get_content_type(), "application/pdf")
        self.assertEqual(attachments[0].get_payload(decode=True), b"%PDF-report")


if __name__ == "__main__":
    unittest.main()

import json
import threading
import unittest
from decimal import Decimal
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from web import api_server


class ApiServerTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), api_server.ApiRequestHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(
        self, path, method="GET", body=None, token=None, webhook_secret=None, cookie=None
    ):
        headers = {}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if webhook_secret:
            headers["X-Webhook-Secret"] = webhook_secret
        if cookie:
            headers["Cookie"] = cookie
        request = Request(self.base_url + path, data=data, headers=headers, method=method)
        opener = build_opener(ProxyHandler({}))
        try:
            response = opener.open(request, timeout=3)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.loads(response.read())

    def test_public_webhook_callback_does_not_require_a_session(self):
        status, response = self.request(
            "/api/webhooks/mpesa",
            method="POST",
            body={"Result": {"ResultCode": 0}},
        )

        self.assertEqual(status, 200)
        self.assertEqual(response, {"received": True})

    @patch.dict("os.environ", {"WEBHOOK_SECRET": "test-webhook-secret"})
    def test_webhook_callback_rejects_an_invalid_secret(self):
        status, response = self.request(
            "/api/webhooks",
            method="POST",
            body={"event": "test"},
            webhook_secret="wrong-secret",
        )

        self.assertEqual(status, 401)
        self.assertEqual(response, {"error": "Invalid webhook secret."})

    def test_api_rejects_requests_without_a_session(self):
        status, response = self.request("/api/bootstrap")

        self.assertEqual(status, 401)
        self.assertEqual(response, {"error": "Sign in to continue."})

    def test_frontend_modules_are_served_without_cache(self):
        opener = build_opener(ProxyHandler({}))
        request = Request(self.base_url + "/app.js", method="HEAD")
        request.add_header("If-Modified-Since", "Wed, 31 Dec 2099 23:59:59 GMT")
        with opener.open(request, timeout=10) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers.get("Cache-Control"), "no-store")

        request = Request(self.base_url + "/api.js")
        with opener.open(request, timeout=10) as response:
            source = response.read().decode("utf-8")
            self.assertEqual(response.headers.get("Cache-Control"), "no-store")
            self.assertIn("export function setSyncStatus", source)

    def test_login_form_cannot_put_credentials_in_the_url(self):
        opener = build_opener(ProxyHandler({}))
        with opener.open(self.base_url + "/", timeout=10) as response:
            source = response.read().decode("utf-8")

        self.assertIn(
            '<form id="login-form" method="post" action="/api/auth/login">',
            source,
        )
        self.assertIn(
            '<button class="button button-primary login-submit" type="submit">',
            source,
        )

    @patch(
        "web.api_server.reports_service.emis_form_a",
        return_value={"academicYear": 2026, "staffCount": 12},
    )
    def test_emis_report_endpoint_passes_academic_year(self, emis_report):
        status, response = api_server.dispatch_api(
            "GET",
            "/api/reports/emis-form-a",
            {"academicYear": "2026"},
        )

        self.assertEqual(status, 200)
        self.assertEqual(response, {"academicYear": 2026, "staffCount": 12})
        emis_report.assert_called_once_with(2026)

    @patch(
        "web.api_server.reports_service.kcse_entry_list",
        return_value={"academicYear": 2026, "candidates": []},
    )
    def test_kcse_entry_list_endpoint_passes_academic_year(self, entry_list):
        status, response = api_server.dispatch_api(
            "GET",
            "/api/reports/kcse-entry-list",
            {"academicYear": "2026"},
        )

        self.assertEqual(status, 200)
        self.assertEqual(response, {"academicYear": 2026, "candidates": []})
        entry_list.assert_called_once_with(2026)

    @patch("web.api_server.web_service.get_management_data")
    @patch("web.api_server.authentication_service.authenticate")
    def test_login_token_can_load_management_data(self, authenticate, get_data):
        user = {"user_id": 7, "display_name": "School Admin"}
        expected = {"students": [], "classes": []}
        authenticate.return_value = user
        get_data.return_value = expected

        status, login = self.request(
            "/api/auth/login",
            method="POST",
            body={"username": "admin", "password": "valid-password"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(login["user"], user)

        status, data = self.request("/api/bootstrap", token=login["token"])

        self.assertEqual(status, 200)
        self.assertEqual(data, expected)

    @patch("web.api_server.web_service.get_management_data", return_value={"students": []})
    @patch("web.api_server.authentication_service.authenticate")
    def test_urlencoded_login_redirects_and_authenticates_with_cookie(
        self, authenticate, get_data
    ):
        user = {"user_id": 7, "display_name": "School Admin"}
        authenticate.return_value = user
        request = Request(
            self.base_url + "/api/auth/login",
            data=urlencode(
                {"username": "admin", "password": "valid-password"}
            ).encode("utf-8"),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )

        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, new_url):
                return None

        opener = build_opener(ProxyHandler({}), NoRedirect())
        try:
            opener.open(request, timeout=3)
            self.fail("Expected the form login to redirect.")
        except HTTPError as response:
            self.assertEqual(response.code, 303)
            self.assertEqual(response.headers["Location"], "/")
            cookie = response.headers["Set-Cookie"].split(";", 1)[0]

        status, data = self.request("/api/bootstrap", cookie=cookie)

        self.assertEqual(status, 200)
        self.assertEqual(data, {"students": []})
        get_data.assert_called_once_with()

    @patch("web.api_server.student_service.register_student", return_value=42)
    def test_student_creation_maps_frontend_fields_to_service(self, register_student):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/students",
            {
                "admissionNumber": "ADM-42",
                "firstName": "Amina",
                "lastName": "Otieno",
                "dateOfBirth": "2010-03-14",
                "gender": "female",
                "nationalId": "12345678",
                "kemisNumber": "KEMIS-42",
                "boarderStatus": "Boarder",
                "bloodGroup": "O+",
                "homeCounty": "Nairobi",
                "homeSubcounty": "Westlands",
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 42})
        self.assertEqual(register_student.call_args.args[3].isoformat(), "2010-03-14")
        self.assertEqual(register_student.call_args.args[8:], (
            "12345678", "KEMIS-42", "Boarder", "O+", "Nairobi", "Westlands"
        ))

    @patch("web.api_server.teacher_service.register_teacher", return_value=17)
    def test_teacher_registration_requires_and_maps_tsc_and_qualification(
        self, register_teacher
    ):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/teachers",
            {
                "employeeNumber": "EMP-17",
                "firstName": "Asha",
                "lastName": "Kimani",
                "employmentDate": "2024-01-01",
                "tsNumber": "TSC-17",
                "qualification": "B.Ed. Physics",
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 17})
        self.assertEqual(
            register_teacher.call_args.args[6:], ("TSC-17", "B.Ed. Physics")
        )

    def test_teacher_registration_rejects_a_missing_tsc_number(self):
        with self.assertRaisesRegex(api_server.ApiError, "tsNumber is required"):
            api_server.dispatch_api(
                "POST",
                "/api/teachers",
                {
                    "employeeNumber": "EMP-17",
                    "firstName": "Asha",
                    "lastName": "Kimani",
                    "employmentDate": "2024-01-01",
                    "qualification": "B.Ed. Physics",
                },
            )

    @patch("web.api_server.allocation_service.assign_class_subject", return_value=22)
    def test_class_subject_assignment_maps_weekly_periods(self, assign_class_subject):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/class-subjects",
            {
                "classId": 3,
                "subjectId": 9,
                "teacherId": 4,
                "academicYear": 2026,
                "term": 1,
                "weeklyPeriods": 5,
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 22})
        self.assertEqual(assign_class_subject.call_args.args, (3, 9, 4, 2026, 1, 5))

    @patch("web.api_server.guardian_service.link_guardian")
    def test_guardian_link_maps_communication_preference(self, link_guardian):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/guardian-links",
            {
                "studentId": 5,
                "guardianId": 12,
                "relationship": "Mother",
                "isPrimary": True,
                "communicationPreference": "Email",
                "resultsNotificationsOptIn": True,
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"created": True})
        self.assertEqual(link_guardian.call_args.args, (5, 12, "Mother", True, "Email", True))

    @patch("web.api_server.guardian_service.link_guardian")
    def test_guardian_link_defaults_omitted_preference_to_sms(self, link_guardian):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/guardian-links",
            {"studentId": 5, "guardianId": 12, "relationship": "Mother"},
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"created": True})
        self.assertEqual(link_guardian.call_args.args, (5, 12, "Mother", False, "SMS", False))

    @patch(
        "web.api_server.guardian_service.get_student_guardians",
        return_value=[
            (12, "Amina", "Otieno", "0712345678", "amina@example.com", "Mother", True, "Both", True)
        ],
    )
    def test_student_contacts_endpoint_returns_contact_preference(self, get_student_guardians):
        status, response = api_server.dispatch_api("GET", "/api/students/5/contacts", {})

        self.assertEqual(status, 200)
        self.assertEqual(response, [{
            "guardianId": 12,
            "firstName": "Amina",
            "lastName": "Otieno",
            "phoneNumber": "0712345678",
            "email": "amina@example.com",
            "relationship": "Mother",
            "isPrimary": True,
            "communicationPreference": "Both",
            "resultsNotificationsOptIn": True,
        }])
        get_student_guardians.assert_called_once_with(5)

    @patch("web.api_server.guardian_service.set_results_notification_opt_in", return_value=1)
    def test_guardian_results_opt_in_can_be_updated(self, update_opt_in):
        status, response = api_server.dispatch_api(
            "PATCH",
            "/api/guardian-links/5/12",
            {"resultsNotificationsOptIn": True},
        )

        self.assertEqual(status, 200)
        self.assertEqual(response["updated"], 1)
        update_opt_in.assert_called_once_with(5, 12, True)

    @patch(
        "web.api_server.examination_notification_service.send_examination_results",
        return_value={"sent": 1, "failed": 0, "deliveries": []},
    )
    def test_send_results_endpoint_uses_student_and_examination_ids(self, send_results):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/students/5/examinations/12/send-results",
            {},
        )

        self.assertEqual(status, 200)
        self.assertEqual(response["sent"], 1)
        send_results.assert_called_once_with(5, 12)

    @patch("web.api_server.result_service.record_assessment_result", return_value=91)
    def test_detailed_result_endpoint_maps_ca_and_exam_components(self, record_result):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/results",
            {
                "studentId": 5,
                "subjectId": 9,
                "examinationId": 12,
                "components": [
                    {
                        "componentType": "CA",
                        "label": "Assignments",
                        "score": 18,
                        "maximumScore": 20,
                    },
                    {
                        "componentType": "Exam",
                        "label": "Final",
                        "score": 65,
                        "maximumScore": 80,
                    },
                ],
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 91})
        self.assertEqual(record_result.call_args.args[3][0]["component_type"], "CA")
        self.assertEqual(record_result.call_args.args[3][1]["maximum_score"], 80.0)

    @patch("web.api_server.attendance_service.get_monthly_attendance_report")
    def test_monthly_attendance_endpoint_returns_per_student_rate(self, report):
        report.return_value = [(7, "ADM-7", "Asha", "Kimani", 20, 17, 1, 1, 1, 90.0)]

        status, response = api_server.dispatch_api(
            "GET",
            "/api/attendance/reports/monthly",
            {"classId": "2", "academicYear": "2026", "term": "2", "month": "3"},
        )

        self.assertEqual(status, 200)
        self.assertEqual(response[0]["attendanceRate"], 90.0)
        report.assert_called_once_with(2, 2026, 2, 3)

    @patch("web.api_server.attendance_service.record_attendance", return_value=31)
    def test_attendance_endpoint_passes_reason_and_academic_term(self, record):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/attendance",
            {
                "studentId": 7,
                "classId": 2,
                "attendanceDate": "2026-04-03",
                "periodNumber": 0,
                "status": "Absent",
                "absenceReason": "Illness",
                "academicYear": 2026,
                "term": 1,
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 31})
        self.assertEqual(record.call_args.args[5:], ("Illness", 2026, 1))

    @patch(
        "web.api_server.attendance_service.get_term_attendance_report",
        return_value=[(7, "ADM-7", "Asha", "Kimani", 20, 17, 1, 1, 1, 90.0)],
    )
    def test_term_attendance_report_api_returns_per_student_rate(self, report):
        status, response = api_server.dispatch_api(
            "GET",
            "/api/attendance/reports/term",
            {"classId": "2", "academicYear": "2026", "term": "2"},
        )

        self.assertEqual(status, 200)
        self.assertEqual(response[0]["attendanceRate"], 90.0)
        report.assert_called_once_with(2, 2026, 2)

    @patch("web.api_server.attendance_service.record_conduct_grade", return_value=14)
    def test_conduct_grade_api_passes_term_and_remarks(self, record):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/conduct-grades",
            {
                "studentId": 7,
                "academicYear": 2026,
                "term": 2,
                "grade": "A",
                "remarks": "Consistently helpful",
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 14})
        record.assert_called_once_with(
            7, 2026, 2, "A", "Consistently helpful"
        )

    @patch("web.api_server.enrollment_service.enroll_student", return_value=30)
    def test_enrollment_endpoint_passes_term(self, enroll):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/enrollments",
            {"studentId": 1, "classId": 2, "academicYear": 2026, "term": 3},
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 30})
        enroll.assert_called_once_with(1, 2, 2026, 3)

    @patch("web.api_server.fees_service.record_payment", return_value=55)
    def test_payment_amount_is_passed_as_decimal(self, record_payment):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/payments",
            {
                "assessmentId": 12,
                "amount": "70.25",
                "paymentMethod": "Bank transfer",
                "reference": "REF-1",
                "mpesaReceiptNumber": "QAB123",
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 55})
        self.assertEqual(record_payment.call_args.args[1], Decimal("70.25"))
        self.assertEqual(record_payment.call_args.args[4], "QAB123")

    @patch("web.api_server.fees_service.create_fee_structure", return_value=33)
    def test_fee_structure_api_maps_term_and_boarder_day_rates(self, create_structure):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/fee-structures",
            {
                "academicYear": 2026,
                "term": 2,
                "name": "Tuition",
                "boarderFee": "15000",
                "dayFee": "10000",
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 33})
        self.assertEqual(
            create_structure.call_args.args,
            (2026, "Tuition", None, 2, Decimal("15000"), Decimal("10000")),
        )

    @patch("web.api_server.fees_service.assess_fee", return_value=34)
    def test_fee_assessment_api_maps_optional_override_and_bursary(self, assess):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/fee-assessments",
            {
                "studentId": 5,
                "feeStructureId": 33,
                "bursaryAmount": "2500",
                "bursaryType": "Government",
                "sponsorName": "County",
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 34})
        self.assertEqual(
            assess.call_args.args,
            (5, 33, None, Decimal("2500"), "County", "Government"),
        )

    @patch(
        "web.api_server.fees_service.get_fee_balance_report",
        return_value=[(5, "ADM-5", "Asha", "Kimani", 2026, 2, 15000, 2500, 1000, 11500)],
    )
    def test_fee_balance_report_api_passes_term_filters(self, get_report):
        status, response = api_server.dispatch_api(
            "GET",
            "/api/fee-balances",
            {"academicYear": "2026", "term": "2"},
        )

        self.assertEqual(status, 200)
        self.assertEqual(response[0]["balance"], 11500)
        get_report.assert_called_once_with(None, 2026, 2)

    @patch("web.api_server.examination_service.create_examination", return_value=23)
    def test_examination_creation_passes_exam_type(self, create_examination):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/examinations",
            {
                "examName": "KCSE Trial",
                "academicYear": 2026,
                "term": 3,
                "startDate": "2026-10-01",
                "endDate": "2026-10-30",
                "examType": "KCSE",
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 23})
        self.assertEqual(create_examination.call_args.args[-1], "KCSE")

    @patch("web.api_server.result_service.record_result", return_value=88)
    def test_result_creation_maps_subject_and_examination_ids(self, record_result):
        status, response = api_server.dispatch_api(
            "POST",
            "/api/results",
            {
                "studentId": 5,
                "subjectId": 9,
                "examinationId": 12,
                "marks": 78.5,
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(response, {"id": 88})
        record_result.assert_called_once_with(5, 9, 12, 78.5)


if __name__ == "__main__":
    unittest.main()

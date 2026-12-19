"""Local HTTP server for the school browser frontend and JSON API."""

import json
import logging
import math
import os
import re
import secrets
import threading
import time
from datetime import date, datetime
from decimal import Decimal
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import psycopg

from services import (
    allocation_service,
    attendance_service,
    authentication_service,
    class_service,
    enrollment_service,
    examination_service,
    examination_notification_service,
    fees_service,
    grading_service,
    guardian_service,
    result_service,
    reports_service,
    student_service,
    subject_service,
    teacher_service,
    web_service,
)


LOGGER = logging.getLogger(__name__)
FRONTEND_ROOT = Path(__file__).resolve().parent.parent / "frontend"
SESSION_TTL_SECONDS = 8 * 60 * 60
MAX_REQUEST_BYTES = 1_000_000
_sessions = {}
_sessions_lock = threading.Lock()


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _json_default(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _text(payload, key):
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, f"{key} is required.")
    return value.strip()


def _integer(payload, key):
    value = payload.get(key)
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        return int(value)
    else:
        raise ApiError(400, f"{key} must be a whole number.") from None


def _optional_text(payload, key):
    value = payload.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ApiError(400, f"{key} must be text.")
    return value.strip() or None


def _text_or_empty(payload, key):
    value = payload.get(key, "")
    if not isinstance(value, str):
        raise ApiError(400, f"{key} must be text.")
    return value.strip()


def _number(payload, key):
    value = payload.get(key)
    if isinstance(value, bool):
        raise ApiError(400, f"{key} must be a number.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ApiError(400, f"{key} must be a number.") from None
    if not math.isfinite(number):
        raise ApiError(400, f"{key} must be a finite number.")
    return number


def _decimal(payload, key):
    value = payload.get(key)
    if isinstance(value, bool):
        raise ApiError(400, f"{key} must be a number.")
    try:
        number = Decimal(str(value))
    except (ArithmeticError, TypeError, ValueError):
        raise ApiError(400, f"{key} must be a number.") from None
    if not number.is_finite():
        raise ApiError(400, f"{key} must be a finite number.")
    return number


def _optional_decimal(payload, key, default=None):
    if payload.get(key) in (None, ""):
        return default
    return _decimal(payload, key)


def _date(payload, key):
    try:
        return date.fromisoformat(_text(payload, key))
    except ValueError as error:
        raise ApiError(400, f"{key} must be a valid YYYY-MM-DD date.") from error


def _optional_date(payload, key):
    value = payload.get(key)
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise ApiError(400, f"{key} must be a valid YYYY-MM-DD date.") from error


def _optional_integer(payload, key, default=None):
    if payload.get(key) in (None, ""):
        return default
    return _integer(payload, key)


def _components(payload):
    values = payload.get("components")
    if not isinstance(values, list):
        raise ApiError(400, "components must be a list.")
    components = []
    for item in values:
        if not isinstance(item, dict):
            raise ApiError(400, "Each assessment component must be an object.")
        components.append(
            {
                "component_type": _text(item, "componentType"),
                "label": _text(item, "label"),
                "score": _number(item, "score"),
                "maximum_score": _number(item, "maximumScore"),
            }
        )
    return components


def _updated(row_count, message):
    if not row_count:
        raise ApiError(404, "Record not found.")
    return 200, {"updated": row_count, "message": message}


def dispatch_api(method, path, payload):
    """Dispatch an authenticated API request and return its status and JSON body."""
    if method == "POST" and path in (
        "/api/webhooks",
        "/api/webhooks/incoming",
        "/api/webhooks/mpesa",
        "/api/webhooks/daraja",
    ):
        LOGGER.info("Received webhook callback at %s", path)
        LOGGER.debug("Webhook callback payload: %s", payload)
        return 200, {"received": True}

    if method == "GET" and path == "/api/bootstrap":
        return 200, web_service.get_management_data()

    if method == "GET" and path == "/api/reports/emis-form-a":
        academic_year = _optional_integer(payload, "academicYear", date.today().year)
        return 200, reports_service.emis_form_a(academic_year)

    if method == "GET" and path == "/api/reports/kcse-entry-list":
        academic_year = _optional_integer(payload, "academicYear", date.today().year)
        return 200, reports_service.kcse_entry_list(academic_year)

    resource_match = re.fullmatch(r"/api/resources/([A-Za-z]+)", path)
    if method == "GET" and resource_match:
        resource = resource_match.group(1)
        data = web_service.get_management_data([resource])
        if resource not in data:
            raise ApiError(404, "Management resource not found.")
        return 200, data

    if method == "POST" and path == "/api/students":
        record_id = student_service.register_student(
            _text(payload, "admissionNumber"),
            _text(payload, "firstName"),
            _text(payload, "lastName"),
            _date(payload, "dateOfBirth"),
            _text(payload, "gender").lower(),
            _optional_text(payload, "address"),
            _optional_text(payload, "phoneNumber"),
            _optional_text(payload, "email"),
            _optional_text(payload, "nationalId"),
            _optional_text(payload, "kemisNumber"),
            _optional_text(payload, "boarderStatus") or "Day",
            _optional_text(payload, "bloodGroup"),
            _optional_text(payload, "homeCounty"),
            _optional_text(payload, "homeSubcounty"),
        )
        return 201, {"id": record_id}
    match = re.fullmatch(r"/api/students/(\d+)(?:/(status|profile))?", path)
    if match and method in ("PUT", "PATCH"):
        student_id = int(match.group(1))
        action = match.group(2)
        if action == "status" and method == "PATCH":
            return _updated(
                student_service.set_student_status(student_id, _text(payload, "status")),
                "Student status updated.",
            )
        if action == "profile" and method == "PUT":
            profile_id = student_service.upsert_student_profile(
                student_id, _text_or_empty(payload, "medicalNotes")
            )
            return 200, {"id": profile_id}
        if action is None and method == "PUT":
            return _updated(
                student_service.update_student(
                    student_id,
                    _text(payload, "firstName"),
                    _text(payload, "lastName"),
                    _date(payload, "dateOfBirth"),
                    _text(payload, "gender").lower(),
                    _optional_text(payload, "address"),
                    _optional_text(payload, "phoneNumber"),
                    _optional_text(payload, "email"),
                    _optional_text(payload, "nationalId"),
                    _optional_text(payload, "kemisNumber"),
                    _optional_text(payload, "boarderStatus") or "Day",
                    _optional_text(payload, "bloodGroup"),
                    _optional_text(payload, "homeCounty"),
                    _optional_text(payload, "homeSubcounty"),
                ),
                "Student updated.",
            )

    match = re.fullmatch(r"/api/students/(\d+)/contacts", path)
    if method == "GET" and match:
        contacts = guardian_service.get_student_guardians(int(match.group(1)))
        return 200, [
            {
                "guardianId": row[0],
                "firstName": row[1],
                "lastName": row[2],
                "phoneNumber": row[3],
                "email": row[4],
                "relationship": row[5],
                "isPrimary": row[6],
                "communicationPreference": row[7],
                "resultsNotificationsOptIn": row[8],
            }
            for row in contacts
        ]

    match = re.fullmatch(r"/api/students/(\d+)/examinations/(\d+)/send-results", path)
    if method == "POST" and match:
        return 200, examination_notification_service.send_examination_results(
            int(match.group(1)), int(match.group(2))
        )

    if method == "POST" and path == "/api/guardians":
        record_id = guardian_service.register_guardian(
            _text(payload, "firstName"),
            _text(payload, "lastName"),
            _text(payload, "phoneNumber"),
            _optional_text(payload, "email"),
        )
        return 201, {"id": record_id}
    if method == "POST" and path == "/api/guardian-links":
        primary_contact = payload.get("isPrimary", False)
        if not isinstance(primary_contact, bool):
            raise ApiError(400, "isPrimary must be true or false.")
        results_notifications_opt_in = payload.get(
            "resultsNotificationsOptIn", False
        )
        if not isinstance(results_notifications_opt_in, bool):
            raise ApiError(400, "resultsNotificationsOptIn must be true or false.")
        guardian_service.link_guardian(
            _integer(payload, "studentId"),
            _integer(payload, "guardianId"),
            _text(payload, "relationship"),
            primary_contact,
            _optional_text(payload, "communicationPreference") or "SMS",
            results_notifications_opt_in,
        )
        return 201, {"created": True}
    match = re.fullmatch(r"/api/guardian-links/(\d+)/(\d+)", path)
    if method == "PATCH" and match:
        updated = guardian_service.set_results_notification_opt_in(
            int(match.group(1)),
            int(match.group(2)),
            payload.get("resultsNotificationsOptIn"),
        )
        return _updated(updated, "Results notification preference updated.")

    if method == "POST" and path == "/api/teachers":
        record_id = teacher_service.register_teacher(
            _text(payload, "employeeNumber"),
            _text(payload, "firstName"),
            _text(payload, "lastName"),
            _optional_text(payload, "email"),
            _optional_text(payload, "phoneNumber"),
            _date(payload, "employmentDate"),
            _text(payload, "tsNumber"),
            _text(payload, "qualification"),
        )
        return 201, {"id": record_id}
    if method == "POST" and path == "/api/teacher-qualifications":
        record_id = teacher_service.add_qualification(
            _integer(payload, "teacherId"),
            _text(payload, "qualification"),
            _optional_integer(payload, "subjectId"),
            _optional_text(payload, "awardingInstitution"),
            _optional_date(payload, "obtainedDate"),
        )
        return 201, {"id": record_id}
    match = re.fullmatch(r"/api/teachers/(\d+)/status", path)
    if method == "PATCH" and match:
        is_active = payload.get("isActive")
        if not isinstance(is_active, bool):
            raise ApiError(400, "isActive must be true or false.")
        return _updated(
            teacher_service.set_teacher_active(int(match.group(1)), is_active),
            "Teacher status updated.",
        )

    if method == "POST" and path == "/api/classes":
        record_id = class_service.create_class(
            _integer(payload, "formLevel"), _text(payload, "streamName")
        )
        return 201, {"id": record_id}

    if method == "POST" and path == "/api/enrollments":
        record_id = enrollment_service.enroll_student(
            _integer(payload, "studentId"),
            _integer(payload, "classId"),
            _integer(payload, "academicYear"),
            _optional_integer(payload, "term", 1),
        )
        return 201, {"id": record_id}
    match = re.fullmatch(r"/api/enrollments/(\d+)", path)
    if method == "PUT" and match:
        return _updated(
            web_service.transfer_enrollment(
                int(match.group(1)), _integer(payload, "classId")
            ),
            "Enrollment transferred.",
        )

    if method == "POST" and path == "/api/subjects":
        record_id = subject_service.register_subject(
            _text(payload, "subjectCode"), _text(payload, "subjectName")
        )
        return 201, {"id": record_id}
    if method == "POST" and path == "/api/teacher-subjects":
        allocation_service.assign_subject(
            _integer(payload, "teacherId"), _integer(payload, "subjectId")
        )
        return 201, {"created": True}
    if method == "POST" and path == "/api/class-subjects":
        record_id = allocation_service.assign_class_subject(
            _integer(payload, "classId"),
            _integer(payload, "subjectId"),
            _integer(payload, "teacherId"),
            _integer(payload, "academicYear"),
            _integer(payload, "term"),
            _optional_integer(payload, "weeklyPeriods", 0),
        )
        return 201, {"id": record_id}
    if method == "POST" and path == "/api/class-teachers":
        record_id = allocation_service.assign_class_teacher(
            _integer(payload, "classId"),
            _integer(payload, "teacherId"),
            _integer(payload, "academicYear"),
            _integer(payload, "term"),
        )
        return 201, {"classId": record_id}
    match = re.fullmatch(r"/api/teacher-subjects/(\d+)/(\d+)", path)
    if method == "DELETE" and match:
        return _updated(
            allocation_service.remove_assignment(
                int(match.group(1)), int(match.group(2))
            ),
            "Teacher removed from subject.",
        )

    if method == "POST" and path == "/api/attendance":
        record_id = attendance_service.record_attendance(
            _integer(payload, "studentId"),
            _date(payload, "attendanceDate"),
            _text(payload, "status"),
            _integer(payload, "classId"),
            _optional_integer(payload, "periodNumber", 0),
            _optional_text(payload, "absenceReason"),
            _optional_integer(payload, "academicYear"),
            _optional_integer(payload, "term"),
        )
        return 201, {"id": record_id}
    if method == "GET" and path == "/api/attendance/sheet":
        rows = attendance_service.get_class_attendance_sheet(
            _integer(payload, "classId"),
            _integer(payload, "academicYear"),
            _integer(payload, "term"),
            _date(payload, "attendanceDate"),
            _optional_integer(payload, "periodNumber", 0),
        )
        return 200, [
            {
                "studentId": row[0],
                "admissionNumber": row[1],
                "firstName": row[2],
                "lastName": row[3],
                "attendanceId": row[4],
                "status": row[5],
                "absenceReason": row[6],
            }
            for row in rows
        ]
    if method == "POST" and path == "/api/attendance/sheet":
        raw_records = payload.get("records")
        if not isinstance(raw_records, list):
            raise ApiError(400, "records must be a list.")
        records = []
        for item in raw_records:
            if not isinstance(item, dict):
                raise ApiError(400, "Each attendance record must be an object.")
            records.append(
                {
                    "student_id": _integer(item, "studentId"),
                    "status": _text(item, "status"),
                    "absence_reason": _optional_text(item, "absenceReason"),
                }
            )
        count = attendance_service.record_class_attendance_sheet(
            _integer(payload, "classId"),
            _integer(payload, "academicYear"),
            _integer(payload, "term"),
            _date(payload, "attendanceDate"),
            records,
            _optional_integer(payload, "periodNumber", 0),
        )
        return 200, {"recorded": count}
    if method == "GET" and path == "/api/attendance/reports/monthly":
        rows = attendance_service.get_monthly_attendance_report(
            _integer(payload, "classId"),
            _integer(payload, "academicYear"),
            _integer(payload, "term"),
            _integer(payload, "month"),
        )
        return 200, [
            {
                "studentId": row[0],
                "admissionNumber": row[1],
                "firstName": row[2],
                "lastName": row[3],
                "recordedDays": row[4],
                "presentDays": row[5],
                "lateDays": row[6],
                "absentDays": row[7],
                "excusedDays": row[8],
                "attendanceRate": row[9],
            }
            for row in rows
        ]
    if method == "GET" and path == "/api/attendance/reports/term":
        rows = attendance_service.get_term_attendance_report(
            _integer(payload, "classId"),
            _integer(payload, "academicYear"),
            _integer(payload, "term"),
        )
        return 200, [
            {
                "studentId": row[0],
                "admissionNumber": row[1],
                "firstName": row[2],
                "lastName": row[3],
                "recordedDays": row[4],
                "presentDays": row[5],
                "lateDays": row[6],
                "absentDays": row[7],
                "excusedDays": row[8],
                "attendanceRate": row[9],
            }
            for row in rows
        ]
    if method == "POST" and path == "/api/conduct-grades":
        record_id = attendance_service.record_conduct_grade(
            _integer(payload, "studentId"),
            _integer(payload, "academicYear"),
            _integer(payload, "term"),
            _text(payload, "grade"),
            _optional_text(payload, "remarks"),
        )
        return 201, {"id": record_id}
    match = re.fullmatch(r"/api/attendance/reports/students/(\d+)", path)
    if method == "GET" and match:
        row = attendance_service.get_student_attendance_rate(
            int(match.group(1)),
            _optional_date(payload, "startDate"),
            _optional_date(payload, "endDate"),
            _optional_integer(payload, "periodNumber", 0),
        )
        return 200, {
            "recordedDays": row[0],
            "presentDays": row[1],
            "lateDays": row[2],
            "absentDays": row[3],
            "excusedDays": row[4],
            "attendanceRate": row[5],
        }

    if method == "POST" and path == "/api/examinations":
        record_id = examination_service.create_examination(
            _text(payload, "examName"),
            _integer(payload, "academicYear"),
            _integer(payload, "term"),
            _date(payload, "startDate"),
            _date(payload, "endDate"),
            _optional_text(payload, "examType") or "Term-End",
        )
        return 201, {"id": record_id}
    if method == "POST" and path == "/api/results":
        if "components" in payload:
            record_id = result_service.record_assessment_result(
                _integer(payload, "studentId"),
                _integer(payload, "subjectId"),
                _integer(payload, "examinationId"),
                _components(payload),
            )
        else:
            record_id = result_service.record_result(
                _integer(payload, "studentId"),
                _integer(payload, "subjectId"),
                _integer(payload, "examinationId"),
                _number(payload, "marks"),
            )
        return 201, {"id": record_id}
    match = re.fullmatch(r"/api/results/(\d+)/components", path)
    if method == "PUT" and match:
        return _updated(
            result_service.update_assessment_result(
                int(match.group(1)), _components(payload)
            ),
            "Assessment components updated.",
        )
    match = re.fullmatch(r"/api/results/(\d+)", path)
    if method == "PUT" and match:
        return _updated(
            result_service.update_result(
                int(match.group(1)), _number(payload, "marks")
            ),
            "Result updated.",
        )
    if method == "POST" and path == "/api/grading-scales":
        record_id = grading_service.add_grading_scale(
            _number(payload, "minimumScore"),
            _number(payload, "maximumScore"),
            _text(payload, "grade"),
            _text(payload, "remark"),
            _optional_text(payload, "scaleName") or "Default",
        )
        return 201, {"id": record_id}
    match = re.fullmatch(r"/api/grading-scales/(\d+)", path)
    if method == "PUT" and match:
        return _updated(
            grading_service.update_grading_scale(
                int(match.group(1)),
                _number(payload, "minimumScore"),
                _number(payload, "maximumScore"),
                _text(payload, "grade"),
                _text(payload, "remark"),
                _optional_text(payload, "scaleName") or "Default",
            ),
            "Grading rule updated.",
        )
    if method == "DELETE" and match:
        return _updated(
            grading_service.delete_grading_scale(int(match.group(1))),
            "Grading rule deleted.",
        )

    if method == "POST" and path == "/api/fee-structures":
        record_id = fees_service.create_fee_structure(
            _integer(payload, "academicYear"),
            _text(payload, "name"),
            _optional_decimal(payload, "amount"),
            _optional_integer(payload, "term", 1),
            _optional_decimal(payload, "boarderFee"),
            _optional_decimal(payload, "dayFee"),
        )
        return 201, {"id": record_id}
    if method == "POST" and path == "/api/fee-assessments":
        record_id = fees_service.assess_fee(
            _integer(payload, "studentId"),
            _integer(payload, "feeStructureId"),
            _optional_decimal(payload, "amountDue"),
            _optional_decimal(payload, "bursaryAmount", 0),
            _optional_text(payload, "sponsorName"),
            _optional_text(payload, "bursaryType"),
        )
        return 201, {"id": record_id}
    if method == "POST" and path == "/api/payments":
        record_id = fees_service.record_payment(
            _integer(payload, "assessmentId"),
            _decimal(payload, "amount"),
            _text(payload, "paymentMethod"),
            _optional_text(payload, "reference"),
            _optional_text(payload, "mpesaReceiptNumber"),
        )
        return 201, {"id": record_id}
    if method == "GET" and path == "/api/fee-balances":
        rows = fees_service.get_fee_balance_report(
            _optional_integer(payload, "studentId"),
            _optional_integer(payload, "academicYear"),
            _optional_integer(payload, "term"),
        )
        return 200, [
            {
                "studentId": row[0],
                "admissionNumber": row[1],
                "firstName": row[2],
                "lastName": row[3],
                "academicYear": row[4],
                "term": row[5],
                "amountDue": row[6],
                "bursaryAmount": row[7],
                "paid": row[8],
                "balance": row[9],
            }
            for row in rows
        ]

    raise ApiError(404, "API endpoint not found.")


def _create_session(user):
    token = secrets.token_urlsafe(32)
    expires_at = time.monotonic() + SESSION_TTL_SECONDS
    with _sessions_lock:
        expired = [
            session_token
            for session_token, (_, expiry) in _sessions.items()
            if expiry <= time.monotonic()
        ]
        for session_token in expired:
            del _sessions[session_token]
        _sessions[token] = (user, expires_at)
    return token


def _get_session(token):
    if not token:
        return None
    with _sessions_lock:
        session = _sessions.get(token)
        if session is None:
            return None
        user, expires_at = session
        if time.monotonic() >= expires_at:
            del _sessions[token]
            return None
        _sessions[token] = (user, time.monotonic() + SESSION_TTL_SECONDS)
        return user


def _delete_session(token):
    with _sessions_lock:
        _sessions.pop(token, None)


class ApiRequestHandler(SimpleHTTPRequestHandler):
    server_version = "SchoolManagement"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_ROOT), **kwargs)

    def send_head(self):
        if not urlsplit(self.path).path.startswith("/api/"):
            if "If-Modified-Since" in self.headers:
                self.headers.replace_header("If-Modified-Since", "")
        return super().send_head()

    def end_headers(self):
        if not urlsplit(self.path).path.startswith("/api/"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _send_json(self, status, payload):
        body = json.dumps(payload, default=_json_default).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ApiError(400, "Invalid Content-Length.") from None
        if length <= 0 or length > MAX_REQUEST_BYTES:
            raise ApiError(400, "Request body is missing or too large.")
        try:
            payload = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ApiError(400, "Request body must be valid JSON.") from None
        if not isinstance(payload, dict):
            raise ApiError(400, "Request body must be a JSON object.")
        return payload

    def _read_login_payload(self):
        content_type = self.headers.get("Content-Type", "").partition(";")[0].strip().lower()
        if content_type != "application/x-www-form-urlencoded":
            return self._read_json(), False

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ApiError(400, "Invalid Content-Length.") from None
        if length <= 0 or length > MAX_REQUEST_BYTES:
            raise ApiError(400, "Request body is missing or too large.")
        try:
            encoded = self.rfile.read(length).decode("utf-8")
            payload = {
                key: values[-1]
                for key, values in parse_qs(
                    encoded, keep_blank_values=True, strict_parsing=True
                ).items()
            }
        except (UnicodeDecodeError, ValueError):
            raise ApiError(400, "Request body must be valid form data.") from None
        return payload, True

    def _token(self):
        authorization = self.headers.get("Authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() == "bearer" and token:
            return token
        for cookie in self.headers.get("Cookie", "").split(";"):
            name, separator, value = cookie.strip().partition("=")
            if separator and name == "school_session":
                return value
        return ""

    def _handle_api(self):
        request_url = urlsplit(self.path)
        path = unquote(request_url.path)
        method = self.command
        try:
            if path == "/api/auth/login" and method == "POST":
                payload, form_submission = self._read_login_payload()
                username = _text(payload, "username")
                password = payload.get("password")
                if not isinstance(password, str) or not password:
                    raise ApiError(400, "Password is required.")
                user = authentication_service.authenticate(username, password)
                if user is None:
                    raise ApiError(401, "Invalid username or password.")
                token = _create_session(user)
                if form_submission:
                    self.send_response(303)
                    self.send_header("Location", "/")
                    self.send_header(
                        "Set-Cookie",
                        f"school_session={token}; Path=/; HttpOnly; SameSite=Strict; "
                        f"Max-Age={SESSION_TTL_SECONDS}",
                    )
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    return
                self._send_json(200, {"token": token, "user": user})
                return

            if method == "POST" and path in (
                "/api/webhooks",
                "/api/webhooks/incoming",
                "/api/webhooks/mpesa",
                "/api/webhooks/daraja",
            ):
                payload = self._read_json()
                webhook_secret = os.getenv("WEBHOOK_SECRET", "").strip()
                if webhook_secret:
                    supplied_secret = self.headers.get("X-Webhook-Secret", "")
                    if not supplied_secret:
                        authorization = self.headers.get("Authorization", "")
                        scheme, _, supplied_secret = authorization.partition(" ")
                        if scheme.lower() != "bearer":
                            supplied_secret = ""
                    if not secrets.compare_digest(supplied_secret, webhook_secret):
                        raise ApiError(401, "Invalid webhook secret.")
                self._send_json(200, {"received": True})
                LOGGER.info("Received webhook callback at %s", path)
                LOGGER.debug("Webhook callback payload: %s", payload)
                return

            token = self._token()
            user = _get_session(token)
            if user is None:
                raise ApiError(401, "Sign in to continue.")

            if path == "/api/auth/logout" and method == "POST":
                _delete_session(token)
                self._send_json(200, {"signedOut": True})
                return

            if method in ("POST", "PUT", "PATCH"):
                payload = self._read_json()
            elif method == "GET":
                payload = {
                    key: values[-1]
                    for key, values in parse_qs(request_url.query).items()
                }
            else:
                payload = {}
            status, response = dispatch_api(method, path, payload)
            self._send_json(status, response)
        except ApiError as error:
            self._send_json(error.status, {"error": str(error)})
        except ValueError as error:
            message = str(error)
            status = 404 if "not found" in message.lower() else 400
            self._send_json(status, {"error": message})
        except psycopg.IntegrityError:
            self._send_json(409, {"error": "The change conflicts with an existing record."})
        except Exception:
            LOGGER.exception("Unhandled API error for %s %s", method, path)
            self._send_json(500, {"error": "The server could not complete the request."})

    def do_GET(self):
        if urlsplit(self.path).path.startswith("/api/"):
            self._handle_api()
        else:
            super().do_GET()

    def do_POST(self):
        self._handle_api()

    def do_PUT(self):
        self._handle_api()

    def do_PATCH(self):
        self._handle_api()

    def do_DELETE(self):
        self._handle_api()

    def list_directory(self, path):
        self.send_error(404, "Not found")
        return None


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    port = int(os.getenv("WEB_PORT", "8000"))
    host = "127.0.0.1"
    server = ThreadingHTTPServer((host, port), ApiRequestHandler)
    LOGGER.info("School frontend and API listening on http://%s:%s", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        LOGGER.info("Shutting down school frontend and API.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

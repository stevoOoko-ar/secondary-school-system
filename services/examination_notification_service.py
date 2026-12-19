"""Opt-in SMS and email delivery for student examination reports."""

import io
import json
import logging
import os
import re
import smtplib
import ssl
from decimal import Decimal
from email.message import EmailMessage
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

from database.connection import get_connection
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from services.guardian_service import get_student_guardians


LOGGER = logging.getLogger(__name__)


class DeliveryError(Exception):
    """A provider-specific delivery failure safe to return to the application."""


def _load_student_report(student_id, examination_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select s.student_id, s.first_name, s.last_name, s.admision_number,
                       e.examination_id, e.exam_name, e.academic_year, e.term
                from students s
                join examinations e on e.examination_id = %s
                where s.student_id = %s
                """,
                (examination_id, student_id),
            )
            student_exam = cursor.fetchone()
            if student_exam is None:
                raise ValueError("Student or examination was not found.")

            cursor.execute(
                """
                select c.class_id, c.form_level, c.stream_name
                from enrollments e
                join classes c on c.class_id = e.class_id
                where e.student_id = %s
                  and e.academic_year = %s
                  and e.term <= %s
                order by e.term desc, e.enrollment_id desc
                limit 1
                """,
                (student_id, student_exam[6], student_exam[7]),
            )
            enrollment = cursor.fetchone()
            class_id = enrollment[0] if enrollment else None

            cursor.execute(
                """
                with candidate_subjects as (
                    select subject_id
                    from class_subjects
                    where class_id = %s and academic_year = %s and term <= %s
                    union
                    select subject_id
                    from results
                    where student_id = %s and examination_id = %s
                )
                select s.subject_id, s.subject_name, r.marks, r.grade, r.remark,
                       r.class_position, r.form_position
                from candidate_subjects cs
                join subjects s on s.subject_id = cs.subject_id
                left join results r
                  on r.student_id = %s and r.examination_id = %s
                 and r.subject_id = cs.subject_id
                order by s.subject_name
                """,
                (
                    class_id, student_exam[6], student_exam[7],
                    student_id, examination_id, student_id, examination_id,
                ),
            )
            subject_rows = cursor.fetchall()

    subjects = [
        {
            "subjectName": row[1],
            "marks": row[2],
            "grade": row[3],
            "remark": row[4],
            "classPosition": row[5],
            "formPosition": row[6],
        }
        for row in subject_rows
    ]
    if not subjects:
        raise ValueError("No assigned or recorded subjects were found for this examination.")

    recorded = [subject for subject in subjects if subject["marks"] is not None]
    total = sum((Decimal(str(item["marks"])) for item in recorded), Decimal("0"))
    position = next(
        (
            subject for subject in recorded
            if subject["classPosition"] is not None or subject["formPosition"] is not None
        ),
        {},
    )
    return {
        "studentId": student_exam[0],
        "firstName": student_exam[1],
        "lastName": student_exam[2],
        "admissionNumber": student_exam[3],
        "examinationId": student_exam[4],
        "examName": student_exam[5],
        "academicYear": student_exam[6],
        "term": student_exam[7],
        "className": (
            f"Form {enrollment[1]} {enrollment[2]}" if enrollment else "Unassigned"
        ),
        "subjects": subjects,
        "recordedCount": len(recorded),
        "totalMarks": total,
        "average": total / len(recorded) if recorded else None,
        "classPosition": position.get("classPosition"),
        "formPosition": position.get("formPosition"),
    }


def _pdf_report(report):
    output = io.BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#315d49"),
    )
    table_data = [["Subject", "Mark (%)", "Grade", "Remark"]]
    for subject in report["subjects"]:
        table_data.append([
            Paragraph(escape(subject["subjectName"]), styles["BodyText"]),
            f'{Decimal(str(subject["marks"])):.2f}' if subject["marks"] is not None else "Pending",
            escape(subject["grade"] or "—"),
            Paragraph(escape(subject["remark"] or ""), styles["BodyText"]),
        ])

    details = [
        ["Student", f'{report["firstName"]} {report["lastName"]}'],
        ["Admission number", report["admissionNumber"]],
        ["Class", report["className"]],
        ["Academic year", str(report["academicYear"])],
        ["Term", str(report["term"])],
        ["Subjects recorded", f'{report["recordedCount"]} of {len(report["subjects"])}'],
    ]
    summary = [
        ["Total marks recorded", f'{report["totalMarks"]:.2f}'],
        [
            "Average (recorded subjects)",
            f'{report["average"]:.2f}%' if report["average"] is not None else "—",
        ],
        ["Class position", str(report["classPosition"] or "—")],
        ["Form position", str(report["formPosition"] or "—")],
    ]

    details_table = Table(details, colWidths=[42 * mm, 130 * mm], hAlign="LEFT")
    details_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
    ]))
    results_table = Table(
        table_data,
        colWidths=[72 * mm, 27 * mm, 25 * mm, 48 * mm],
        repeatRows=1,
    )
    results_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#edf2ee")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#87938a")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
    ]))
    summary_table = Table(summary, colWidths=[65 * mm, 35 * mm], hAlign="LEFT")
    summary_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
    ]))
    story = [
        Paragraph("Student Term Report", title_style),
        Paragraph(
            f'{escape(report["examName"])} · {report["academicYear"]} · '
            f'Term {report["term"]}',
            ParagraphStyle("ReportSubtitle", parent=styles["BodyText"], alignment=TA_CENTER),
        ),
        Spacer(1, 8 * mm),
        details_table,
        Spacer(1, 6 * mm),
        results_table,
        Spacer(1, 6 * mm),
        summary_table,
    ]
    document.build(story)
    return output.getvalue()


def _format_phone_number(phone_number):
    number = phone_number.strip()
    if number.startswith("+") and number[1:].isdigit():
        return number
    if len(number) == 10 and number.startswith("0") and number.isdigit():
        return "+254" + number[1:]
    if len(number) == 12 and number.startswith("254") and number.isdigit():
        return "+" + number
    raise DeliveryError("Recipient phone number is not in a supported format.")


def _send_sms(phone_number, message):
    username = os.getenv("AFRICASTALKING_USERNAME", "").strip()
    api_key = os.getenv("AFRICASTALKING_API_KEY", "").strip()
    if not username or not api_key:
        raise DeliveryError("Africa's Talking is not configured.")
    environment = os.getenv("AFRICASTALKING_ENVIRONMENT", "sandbox").strip().lower()
    endpoints = {
        "sandbox": "https://sandbox.africastalking.com/version1/messaging",
        "production": "https://api.africastalking.com/version1/messaging",
    }
    if environment not in endpoints:
        raise DeliveryError("AFRICASTALKING_ENVIRONMENT must be sandbox or production.")

    payload = {
        "username": username,
        "to": _format_phone_number(phone_number),
        "message": message,
    }
    sender_id = os.getenv("AFRICASTALKING_SENDER_ID", "").strip()
    if sender_id:
        payload["from"] = sender_id
    request = Request(
        endpoints[environment],
        data=urlencode(payload).encode("utf-8"),
        headers={
            "apiKey": api_key,
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    try:
        with urlopen(request, timeout=20) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise DeliveryError(f"SMS provider rejected the request (HTTP {error.code}).") from None
    except (URLError, TimeoutError, OSError):
        raise DeliveryError("Could not reach the SMS provider.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise DeliveryError("SMS provider returned an invalid response.") from None

    if not isinstance(response_data, dict):
        raise DeliveryError("SMS provider returned an invalid response.")
    message_data = response_data.get("SMSMessageData")
    if not isinstance(message_data, dict):
        raise DeliveryError("SMS provider returned an invalid response.")
    recipients = message_data.get("Recipients")
    if (
        not isinstance(recipients, list)
        or not recipients
        or not isinstance(recipients[0], dict)
        or str(recipients[0].get("statusCode")) != "101"
    ):
        raise DeliveryError("SMS provider did not accept the message.")


def _send_email(recipient, report, pdf):
    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip()
    if not host or not sender:
        raise DeliveryError("SMTP_HOST and SMTP_FROM must be configured.")
    email_pattern = r"[^@\s]+@[^@\s]+\.[^@\s]+"
    if not re.fullmatch(email_pattern, recipient) or not re.fullmatch(email_pattern, sender):
        raise DeliveryError("SMTP_FROM or the recipient email address is invalid.")
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError:
        raise DeliveryError("SMTP_PORT must be a whole number.") from None
    if not 1 <= port <= 65535:
        raise DeliveryError("SMTP_PORT must be between 1 and 65535.")
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    if bool(username) != bool(password):
        raise DeliveryError("Configure both SMTP_USERNAME and SMTP_PASSWORD, or neither.")
    use_ssl = os.getenv("SMTP_USE_SSL", "false").strip().lower()
    if use_ssl not in ("true", "false"):
        raise DeliveryError("SMTP_USE_SSL must be true or false.")

    message = EmailMessage()
    message["Subject"] = (
        f'Examination results: {report["firstName"]} {report["lastName"]} '
        f'· {report["examName"]}'
    )
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        f'Attached is {report["firstName"]} {report["lastName"]}’s '
        f'{report["examName"]} term report for {report["academicYear"]}, '
        f'Term {report["term"]}.'
    )
    filename = (
        f'student-report-{report["studentId"]}-{report["academicYear"]}-'
        f'term-{report["term"]}.pdf'
    )
    message.add_attachment(pdf, maintype="application", subtype="pdf", filename=filename)

    try:
        if use_ssl == "true":
            client = smtplib.SMTP_SSL(host, port, timeout=20, context=ssl.create_default_context())
        else:
            client = smtplib.SMTP(host, port, timeout=20)
        with client:
            if use_ssl == "false":
                client.starttls(context=ssl.create_default_context())
            if username:
                client.login(username, password)
            refused = client.send_message(message)
            if refused:
                raise DeliveryError("SMTP server refused the recipient.")
    except (smtplib.SMTPException, OSError, TimeoutError):
        raise DeliveryError("Email delivery failed.") from None


def _sms_summary(report):
    average = (
        f'{report["average"]:.2f}%'
        if report["average"] is not None
        else "not available"
    )
    return (
        f'{report["firstName"]} {report["lastName"]}: {report["examName"]}, '
        f'Term {report["term"]} {report["academicYear"]}. '
        f'Average {average} ({report["recordedCount"]}/{len(report["subjects"])} subjects).'
    )


def send_examination_results(student_id, examination_id):
    report = _load_student_report(student_id, examination_id)
    guardians = get_student_guardians(student_id)
    opted_in = [guardian for guardian in guardians if guardian[8]]
    if not opted_in:
        raise ValueError("No linked guardian has opted in to examination result notifications.")

    email_recipients = [
        guardian for guardian in opted_in
        if guardian[7] in ("Email", "Both") and guardian[4]
    ]
    pdf = _pdf_report(report) if email_recipients else None
    sms_message = _sms_summary(report)
    deliveries = []

    for guardian in opted_in:
        guardian_id, first_name, last_name = guardian[0], guardian[1], guardian[2]
        guardian_name = f"{first_name} {last_name}"
        preference = guardian[7]
        if preference not in ("SMS", "Email", "Both"):
            raise ValueError("A linked guardian has an unsupported communication preference.")
        if preference in ("SMS", "Both"):
            if not guardian[3]:
                deliveries.append({
                    "guardianId": guardian_id,
                    "guardianName": guardian_name,
                    "channel": "SMS",
                    "status": "failed",
                    "message": "Guardian has no phone number.",
                })
            else:
                try:
                    _send_sms(guardian[3], sms_message)
                    deliveries.append({
                        "guardianId": guardian_id,
                        "guardianName": guardian_name,
                        "channel": "SMS",
                        "status": "sent",
                    })
                except DeliveryError as error:
                    LOGGER.warning("SMS delivery failed for guardian %s: %s", guardian_id, error)
                    deliveries.append({
                        "guardianId": guardian_id,
                        "guardianName": guardian_name,
                        "channel": "SMS",
                        "status": "failed",
                        "message": str(error),
                    })
        if preference in ("Email", "Both"):
            if not guardian[4]:
                deliveries.append({
                    "guardianId": guardian_id,
                    "guardianName": guardian_name,
                    "channel": "Email",
                    "status": "failed",
                    "message": "Guardian has no email address.",
                })
            else:
                try:
                    _send_email(guardian[4], report, pdf)
                    deliveries.append({
                        "guardianId": guardian_id,
                        "guardianName": guardian_name,
                        "channel": "Email",
                        "status": "sent",
                    })
                except DeliveryError as error:
                    LOGGER.warning("Email delivery failed for guardian %s: %s", guardian_id, error)
                    deliveries.append({
                        "guardianId": guardian_id,
                        "guardianName": guardian_name,
                        "channel": "Email",
                        "status": "failed",
                        "message": str(error),
                    })

    sent = sum(item["status"] == "sent" for item in deliveries)
    failed = sum(item["status"] == "failed" for item in deliveries)
    return {
        "sent": sent,
        "failed": failed,
        "deliveries": deliveries,
        "message": f"{sent} notification(s) sent; {failed} failed.",
    }

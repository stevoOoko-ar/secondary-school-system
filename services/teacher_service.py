"""Teacher management."""

import re

from database.connection import get_connection


def register_teacher(
    employee_number,
    first_name,
    last_name,
    email,
    phone_number,
    employment_date,
    ts_number,
    qualification,
):
    if not re.fullmatch(r"[A-Za-z0-9-]+", employee_number.strip()):
        raise ValueError("Employee number may contain letters, numbers, and hyphens.")
    if not ts_number or not ts_number.strip():
        raise ValueError("TSC number is required.")
    if len(ts_number.strip()) > 30:
        raise ValueError("TSC number must be 30 characters or fewer.")
    if not qualification or not qualification.strip():
        raise ValueError("Qualification is required.")
    if len(qualification.strip()) > 150:
        raise ValueError("Qualification must be 150 characters or fewer.")
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Invalid email address.")
    if phone_number and (not phone_number.isdigit() or len(phone_number) != 10):
        raise ValueError("Phone number must contain exactly 10 digits.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into teachers
                    (employee_number, ts_number, qualification, first_name, last_name,
                     email, phone_number, employment_date)
                values (%s, %s, %s, %s, %s, %s, %s, %s)
                returning teacher_id
                """,
                (
                    employee_number.strip(),
                    ts_number.strip(),
                    qualification.strip(),
                    first_name.strip(),
                    last_name.strip(),
                    email or None,
                    phone_number or None,
                    employment_date,
                ),
            )
            return cursor.fetchone()[0]


def list_teachers(active_only=False):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select teacher_id, employee_number, ts_number, qualification,
                       first_name, last_name,
                       email, phone_number, employment_date, is_active
                from teachers
                where (%s = false or is_active=true)
                order by last_name, first_name
                """,
                (active_only,),
            )
            return cursor.fetchall()


def set_teacher_active(teacher_id, is_active):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "update teachers set is_active=%s where teacher_id=%s",
                (is_active, teacher_id),
            )
            return cursor.rowcount 


def add_qualification(
    teacher_id, qualification, subject_id=None, awarding_institution=None, obtained_date=None
):
    if not qualification.strip():
        raise ValueError("Qualification is required.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into teacher_qualifications
                    (teacher_id, subject_id, qualification, awarding_institution, obtained_date)
                values (%s, %s, %s, %s, %s)
                returning qualification_id
                """,
                (
                    teacher_id,
                    subject_id,
                    qualification.strip(),
                    awarding_institution.strip() if awarding_institution else None,
                    obtained_date,
                ),
            )
            return cursor.fetchone()[0]


def qualification_matches_subject(qualification, subject_name):
    normalized_qualification = (qualification or "").casefold()
    normalized_subject = subject_name.casefold()
    if normalized_subject in normalized_qualification:
        return True
    return (
        normalized_subject in {"physics", "chemistry", "biology"}
        and "science" in normalized_qualification
    )


def list_qualifications(teacher_id=None):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select q.qualification_id, q.teacher_id, q.subject_id,
                       q.qualification, q.awarding_institution, q.obtained_date
                from teacher_qualifications q
                where (%s::integer is null or q.teacher_id=%s)
                order by q.teacher_id, q.qualification
                """,
                (teacher_id, teacher_id),
            )
            return cursor.fetchall()

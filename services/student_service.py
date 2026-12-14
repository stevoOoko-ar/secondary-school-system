"""Student registration and record management."""

from datetime import date
import re

from database.connection import get_connection


VALID_STATUSES = ("Active", "Transfered", "Graduated", "Withdrawn")


def validate_admission_number(admission_number):
    admission_number = admission_number.strip()
    if not re.fullmatch(r"[A-Za-z0-9-]+", admission_number):
        raise ValueError("Admission number may contain letters, numbers, and hyphens.")
    return admission_number


def register_student(admission_number, first_name, last_name, date_of_birth, gender):
    if gender not in ("male", "female"):
        raise ValueError("Gender must be male or female.")
    if date_of_birth >= date.today():
        raise ValueError("Date of birth must be in the past.")
    if not first_name.strip() or not last_name.strip():
        raise ValueError("First and last names are required.")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into students
                    (admision_number, first_name, last_name, date_of_birth, gender)
                values (%s, %s, %s, %s, %s)
                returning student_id
                """,
                (
                    validate_admission_number(admission_number),
                    first_name.strip(),
                    last_name.strip(),
                    date_of_birth,
                    gender,
                ),
            )
            return cursor.fetchone()[0]


def get_student(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select student_id, admision_number, first_name, last_name,
                       date_of_birth, gender, admision_date, status
                from students where student_id = %s
                """,
                (student_id,),
            )
            return cursor.fetchone()


def list_students():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select student_id, admision_number, first_name, last_name,
                       date_of_birth, gender, status
                from students order by last_name, first_name
                """
            )
            return cursor.fetchall()


def search_students(search_text):
    pattern = f"%{search_text.strip()}%"
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select student_id, admision_number, first_name, last_name,
                       date_of_birth, gender, status
                from students
                where admision_number ilike %s
                   or first_name ilike %s
                   or last_name ilike %s
                order by last_name, first_name
                """,
                (pattern, pattern, pattern),
            )
            return cursor.fetchall()


def update_student(student_id, first_name, last_name, date_of_birth, gender):
    if gender not in ("male", "female"):
        raise ValueError("Gender must be male or female.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                update students
                set first_name=%s, last_name=%s, date_of_birth=%s, gender=%s
                where student_id=%s
                """,
                (first_name.strip(), last_name.strip(), date_of_birth, gender, student_id),
            )
            return cursor.rowcount


def set_student_status(student_id, status):
    if status not in VALID_STATUSES:
        raise ValueError("Invalid student status.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "update students set status=%s where student_id=%s",
                (status, student_id),
            )
            return cursor.rowcount


def get_student_profile(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select profile_id, student_id, medical_notes
                from student_profiles
                where student_id=%s
                """,
                (student_id,),
            )
            return cursor.fetchone()


def upsert_student_profile(student_id, medical_notes):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into student_profiles (student_id, medical_notes)
                values (%s, %s)
                on conflict (student_id)
                do update set medical_notes=excluded.medical_notes
                returning profile_id
                """,
                (student_id, medical_notes),
            )
            return cursor.fetchone()[0]
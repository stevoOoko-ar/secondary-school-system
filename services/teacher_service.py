"""Teacher management."""

import re

from database.connection import get_connection


def register_teacher(employee_number, first_name, last_name, email, phone_number, employment_date):
    if not re.fullmatch(r"[A-Za-z0-9-]+", employee_number.strip()):
        raise ValueError("Employee number may contain letters, numbers, and hyphens.")
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Invalid email address.")
    if phone_number and (not phone_number.isdigit() or len(phone_number) != 10):
        raise ValueError("Phone number must contain exactly 10 digits.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into teachers
                    (employee_number, first_name, last_name, email, phone_number, employment_date)
                values (%s, %s, %s, %s, %s, %s)
                returning teacher_id
                """,
                (
                    employee_number.strip(),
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
                select teacher_id, employee_number, first_name, last_name,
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

"""Examination management."""

from datetime import date

from database.connection import get_connection


EXAM_TYPES = ("Mid-Term", "Term-End", "Mock-1", "Mock-2", "KCSE")


def create_examination(
    exam_name, academic_year, term, start_date, end_date, exam_type="Term-End"
):
    if term not in (1, 2, 3):
        raise ValueError("Term must be 1, 2, or 3.")
    if exam_type not in EXAM_TYPES:
        raise ValueError(f"Exam type must be one of: {', '.join(EXAM_TYPES)}.")
    if end_date < start_date:
        raise ValueError("End date cannot be before start date.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into examinations
                    (exam_name, academic_year, term, start_date, end_date, exam_type)
                values (%s, %s, %s, %s, %s, %s)
                returning examination_id
                """,
                (
                    exam_name.strip(),
                    academic_year,
                    term,
                    start_date,
                    end_date,
                    exam_type,
                ),
            )
            return cursor.fetchone()[0]


def list_examinations():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select examination_id, exam_name, academic_year, term,
                       start_date, end_date, exam_type
                from examinations
                order by academic_year desc, term, exam_name
                """
            )
            return cursor.fetchall()


def get_examination(examination_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select examination_id, exam_name, academic_year, term,
                       start_date, end_date, exam_type
                from examinations
                where examination_id = %s
                """,
                (examination_id,),
            )
            return cursor.fetchone()
"""Student class enrollment operations."""

from database.connection import get_connection


def enroll_student(student_id, class_id, academic_year):
    if academic_year < 2026 or academic_year > 2036:
        raise ValueError("Academic year must be between 2026 and 2036.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into enrollments (student_id, class_id, academic_year)
                values (%s, %s, %s)
                returning enrollment_id
                """,
                (student_id, class_id, academic_year),
            )
            return cursor.fetchone()[0]


def transfer_student(student_id, class_id, academic_year):
    if academic_year < 2026 or academic_year > 2036:
        raise ValueError("Academic year must be between 2026 and 2036.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                update enrollments
                set class_id=%s
                where student_id=%s and academic_year=%s
                """,
                (class_id, student_id, academic_year),
            )
            return cursor.rowcount


def get_student_history(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select e.enrollment_id, e.academic_year, c.form_level,
                       c.stream_name, e.enrollment_date
                from enrollments e
                join classes c on c.class_id=e.class_id
                where e.student_id=%s
                order by e.academic_year desc
                """,
                (student_id,),
            )
            return cursor.fetchall()

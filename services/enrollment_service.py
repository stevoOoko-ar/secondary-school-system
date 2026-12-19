"""Student class enrollment operations."""

from database.connection import get_connection


def enroll_student(student_id, class_id, academic_year, term=1):
    if academic_year < 2026 or academic_year > 2036:
        raise ValueError("Academic year must be between 2026 and 2036.")
    if term not in (1, 2, 3):
        raise ValueError("Term must be 1, 2, or 3.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "select status from students where student_id=%s",
                (student_id,),
            )
            student = cursor.fetchone()
            if student is None:
                raise ValueError("Student not found.")

            cursor.execute(
                "select class_id from classes where class_id=%s",
                (class_id,),
            )
            if cursor.fetchone() is None:
                raise ValueError("Class not found.")

            cursor.execute(
                """
                insert into enrollments (student_id, class_id, academic_year, term)
                values (%s, %s, %s, %s)
                returning enrollment_id
                """,
                (student_id, class_id, academic_year, term),
            )
            return cursor.fetchone()[0]


def transfer_student(student_id, class_id, academic_year, term=1):
    if academic_year < 2026 or academic_year > 2036:
        raise ValueError("Academic year must be between 2026 and 2036.")
    if term not in (1, 2, 3):
        raise ValueError("Term must be 1, 2, or 3.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                update enrollments
                set class_id=%s
                where student_id=%s and academic_year=%s and term=%s
                """,
                (class_id, student_id, academic_year, term),
            )
            return cursor.rowcount


def get_student_history(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select e.enrollment_id, e.academic_year, e.term, c.form_level,
                       c.stream_name, e.enrollment_date
                from enrollments e
                join classes c on c.class_id=e.class_id
                where e.student_id=%s
                order by e.academic_year desc, e.term desc
                """,
                (student_id,),
            )
            return cursor.fetchall()

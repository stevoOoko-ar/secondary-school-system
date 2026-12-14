"""Class and enrollment reporting operations."""

from database.connection import get_connection


def create_class(form_level, stream_name):
    if form_level not in (1, 2, 3, 4):
        raise ValueError("Form level must be between 1 and 4.")
    if not stream_name.strip():
        raise ValueError("Stream name is required.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into classes (form_level, stream_name)
                values (%s, %s)
                returning class_id
                """,
                (form_level, stream_name.strip()),
            )
            return cursor.fetchone()[0]


def list_classes():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "select class_id, form_level, stream_name from classes order by form_level, stream_name"
            )
            return cursor.fetchall()


def search_classes(form_level=None, stream_name=None):
    stream_pattern = f"%{stream_name}% " if stream_name else None
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select class_id, form_level, stream_name
                from classes
                where (%s::smallint is null or form_level=%s)
                  and (%s::text is null or stream_name ilike %s)
                order by form_level, stream_name
                """,
                (
                    form_level,
                    form_level,
                    stream_name,
                    stream_pattern,
                ),
            )
            return cursor.fetchall()


def get_class_students(class_id, academic_year=None):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select s.student_id, s.admision_number, s.first_name, s.last_name,
                       e.academic_year, e.enrollment_date
                from enrollments e
                join students s on s.student_id=e.student_id
                where e.class_id=%s
                  and (%s::smallint is null or e.academic_year=%s)
                order by s.last_name, s.first_name
                """,
                (class_id, academic_year, academic_year),
            )
            return cursor.fetchall()

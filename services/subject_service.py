"""Subject management."""

from database.connection import get_connection


def register_subject(subject_code, subject_name):
    if not subject_code.strip() or not subject_name.strip():
        raise ValueError("Subject code and name are required.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into subjects (subject_code, subject_name)
                values (%s, %s)
                returning subject_id
                """,
                (subject_code.strip().upper(), subject_name.strip()),
            )
            return cursor.fetchone()[0]


def list_subjects():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "select subject_id, subject_code, subject_name from subjects order by subject_name"
            )
            return cursor.fetchall()


def update_subject(subject_id, subject_code, subject_name):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                update subjects
                set subject_code=%s, subject_name=%s
                where subject_id=%s
                """,
                (subject_code.strip().upper(), subject_name.strip(), subject_id),
            )
            return cursor.rowcount

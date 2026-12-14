"""Teacher-subject allocation operations."""

from database.connection import get_connection


def assign_subject(teacher_id, subject_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into teacher_subjects (teacher_id, subject_id)
                values (%s, %s)
                """,
                (teacher_id, subject_id),
            )


def remove_assignment(teacher_id, subject_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "delete from teacher_subjects where teacher_id=%s and subject_id=%s",
                (teacher_id, subject_id),
            )
            return cursor.rowcount


def get_teacher_subjects(teacher_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select s.subject_id, s.subject_code, s.subject_name, ts.assigned_at
                from teacher_subjects ts
                join subjects s on s.subject_id=ts.subject_id
                where ts.teacher_id=%s
                order by s.subject_name
                """,
                (teacher_id,),
            )
            return cursor.fetchall()

"""Teacher-subject allocation operations."""

from database.connection import get_connection
from services.teacher_service import qualification_matches_subject


def _validate_subject_qualification(cursor, teacher_id, subject_id):
    cursor.execute(
        """
        select s.subject_name, t.qualification, q.qualification
        from teachers t
        cross join subjects s
        left join teacher_qualifications q
          on q.teacher_id=t.teacher_id
         and (q.subject_id is null or q.subject_id=s.subject_id)
        where t.teacher_id=%s and s.subject_id=%s
        """,
        (teacher_id, subject_id),
    )
    qualifications = cursor.fetchall()
    if not qualifications:
        raise ValueError("Teacher or subject not found.")
    subject_name = qualifications[0][0]
    if not any(
        qualification_matches_subject(qualification, subject_name)
        for _, teacher_qualification, recorded_qualification in qualifications
        for qualification in (teacher_qualification, recorded_qualification)
    ):
        raise ValueError(
            f"Teacher qualification must include {subject_name} or an accepted related field."
        )


def assign_subject(teacher_id, subject_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            _validate_subject_qualification(cursor, teacher_id, subject_id)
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


def assign_class_subject(
    class_id, subject_id, teacher_id, academic_year, term, weekly_periods=0
):
    if academic_year < 2026 or academic_year > 2036:
        raise ValueError("Academic year must be between 2026 and 2036.")
    if term not in (1, 2, 3):
        raise ValueError("Term must be 1, 2, or 3.")
    if not isinstance(weekly_periods, int) or isinstance(weekly_periods, bool) or weekly_periods < 0:
        raise ValueError("Weekly periods must be a non-negative whole number.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            _validate_subject_qualification(cursor, teacher_id, subject_id)
            cursor.execute(
                """
                insert into class_subjects
                    (class_id, subject_id, teacher_id, academic_year, term, weekly_periods)
                values (%s, %s, %s, %s, %s, %s)
                returning class_subject_id
                """,
                (class_id, subject_id, teacher_id, academic_year, term, weekly_periods),
            )
            return cursor.fetchone()[0]


def list_class_subjects():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select cs.class_subject_id, cs.class_id, cs.subject_id,
                       cs.teacher_id, cs.academic_year, cs.term, cs.weekly_periods,
                       c.form_level, c.stream_name,
                       s.subject_code, s.subject_name,
                       t.first_name, t.last_name
                from class_subjects cs
                join classes c on c.class_id=cs.class_id
                join subjects s on s.subject_id=cs.subject_id
                join teachers t on t.teacher_id=cs.teacher_id
                order by cs.academic_year desc, cs.term, c.form_level,
                         c.stream_name, s.subject_name, t.last_name
                """
            )
            return cursor.fetchall()


def assign_class_teacher(class_id, teacher_id, academic_year, term):
    if academic_year < 2026 or academic_year > 2036:
        raise ValueError("Academic year must be between 2026 and 2036.")
    if term not in (1, 2, 3):
        raise ValueError("Term must be 1, 2, or 3.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into class_teacher_assignments
                    (class_id, teacher_id, academic_year, term, is_form_teacher)
                values (%s, %s, %s, %s, true)
                on conflict (class_id, academic_year, term)
                do update set teacher_id=excluded.teacher_id,
                              is_form_teacher=true,
                              assigned_at=current_timestamp
                returning class_id
                """,
                (class_id, teacher_id, academic_year, term),
            )
            return cursor.fetchone()[0]


def list_class_teachers():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select a.class_id, a.teacher_id, a.academic_year, a.term,
                       a.is_form_teacher,
                       c.form_level, c.stream_name, t.first_name, t.last_name
                from class_teacher_assignments a
                join classes c on c.class_id=a.class_id
                join teachers t on t.teacher_id=a.teacher_id
                order by a.academic_year desc, a.term, c.form_level, c.stream_name
                """
            )
            return cursor.fetchall()

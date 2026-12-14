"""Student examination result operations."""

from database.connection import get_connection


def validate_marks(marks):
    marks = float(marks)
    if marks < 0 or marks > 100:
        raise ValueError("Marks must be between 0 and 100.")
    return marks


def record_result(student_id, subject_id, examination_id, marks):
    marks = validate_marks(marks)
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into results (student_id, subject_id, examination_id, marks)
                values (%s, %s, %s, %s)
                returning result_id
                """,
                (student_id, subject_id, examination_id, marks),
            )
            return cursor.fetchone()[0]


def update_result(result_id, marks):
    marks = validate_marks(marks)
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "update results set marks = %s where result_id = %s",
                (marks, result_id),
            )
            return cursor.rowcount


def get_examination_results(examination_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select r.result_id, s.admision_number, s.first_name, s.last_name,
                       sub.subject_code, sub.subject_name, r.marks, r.recorded_at
                from results r
                join students s on s.student_id = r.student_id
                join subjects sub on sub.subject_id = r.subject_id
                where r.examination_id = %s
                order by sub.subject_name, s.last_name, s.first_name
                """,
                (examination_id,),
            )
            return cursor.fetchall()


def get_student_history(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select e.academic_year, e.term, e.exam_name, sub.subject_code,
                       sub.subject_name, r.marks, r.recorded_at
                from results r
                join examinations e on e.examination_id = r.examination_id
                join subjects sub on sub.subject_id = r.subject_id
                where r.student_id = %s
                order by e.academic_year desc, e.term, sub.subject_name
                """,
                (student_id,),
            )
            return cursor.fetchall()


def get_subject_performance(examination_id, subject_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select count(*), avg(marks), min(marks), max(marks)
                from results
                where examination_id = %s and subject_id = %s
                """,
                (examination_id, subject_id),
            )
            return cursor.fetchone()

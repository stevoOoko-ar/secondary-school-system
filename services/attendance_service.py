"""Attendance operations using the additive attendance table."""

from database.connection import get_connection
import psycopg


VALID_STATUSES = ("Present", "Absent", "Late", "Excused")


def record_attendance(student_id, attendance_date, status):
    if status not in VALID_STATUSES:
        raise ValueError("Status must be Present, Absent, Late, or Excused.")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into attendance (student_id, attendance_date, status)
                values (%s, %s, %s)
                returning attendance_id
                """,
                (student_id, attendance_date, status),
            )
            return cursor.fetchone()[0]


def get_attendance_for_student(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select attendance_id, attendance_date, status, recorded_at
                from attendance
                where student_id = %s
                order by attendance_date desc
                """,
                (student_id,),
            )
            return cursor.fetchall()


def get_attendance_for_date(attendance_date):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select a.attendance_id, s.admision_number,
                       s.first_name, s.last_name, a.status
                from attendance a
                join students s on s.student_id = a.student_id
                where a.attendance_date = %s
                order by s.last_name, s.first_name
                """,
                (attendance_date,),
            )
            return cursor.fetchall()
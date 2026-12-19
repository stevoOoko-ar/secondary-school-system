"""Attendance entry, class sheets, and attendance reports."""

import calendar

from database.connection import get_connection


VALID_STATUSES = ("Present", "Absent", "Late", "Excused")


def _validate_attendance(status, period_number, absence_reason=None):
    if status not in VALID_STATUSES:
        raise ValueError("Status must be Present, Absent, Late, or Excused.")
    if not isinstance(period_number, int) or isinstance(period_number, bool) or period_number < 0:
        raise ValueError("Period number must be zero (daily) or a positive whole number.")
    if absence_reason is not None and not isinstance(absence_reason, str):
        raise ValueError("Absence reason must be text.")
    if absence_reason is None:
        return None
    return absence_reason.strip() or None


def record_attendance(
    student_id,
    attendance_date,
    status,
    class_id,
    period_number=0,
    absence_reason=None,
    academic_year=None,
    term=None,
):
    absence_reason = _validate_attendance(status, period_number, absence_reason)
    if class_id is None:
        raise ValueError("Class is required for attendance.")
    if (academic_year is None) != (term is None):
        raise ValueError("Academic year and term must be supplied together.")
    if term is not None and term not in (1, 2, 3):
        raise ValueError("Term must be 1, 2, or 3.")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            if academic_year is not None:
                cursor.execute(
                    """
                    select 1 from enrollments
                    where student_id=%s and class_id=%s
                      and academic_year=%s and term=%s
                    """,
                    (student_id, class_id, academic_year, term),
                )
                if cursor.fetchone() is None:
                    raise ValueError(
                        "Student must be enrolled in this class for the selected term."
                    )
            cursor.execute(
                """
                insert into attendance
                    (student_id, class_id, attendance_date, period_number, status,
                     absence_reason, academic_year, term)
                values (%s, %s, %s, %s, %s, %s, %s, %s)
                on conflict
                    (student_id, (coalesce(class_id, 0)), attendance_date, period_number)
                do update set
                    status=excluded.status,
                    absence_reason=excluded.absence_reason,
                    academic_year=coalesce(excluded.academic_year, attendance.academic_year),
                    term=coalesce(excluded.term, attendance.term),
                    recorded_at=current_timestamp
                returning attendance_id
                """,
                (
                    student_id, class_id, attendance_date, period_number, status,
                    absence_reason, academic_year, term,
                ),
            )
            return cursor.fetchone()[0]


def get_attendance_for_student(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select attendance_id, class_id, attendance_date, period_number,
                       status, absence_reason, academic_year, term, recorded_at
                from attendance
                where student_id = %s
                order by attendance_date desc, period_number
                """,
                (student_id,),
            )
            return cursor.fetchall()


def get_attendance_for_date(attendance_date, class_id=None, period_number=0):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select a.attendance_id, s.admision_number,
                       s.first_name, s.last_name, a.class_id,
                       a.period_number, a.status, a.absence_reason,
                       a.academic_year, a.term
                from attendance a
                join students s on s.student_id = a.student_id
                where a.attendance_date = %s
                  and (%s::integer is null or a.class_id = %s)
                  and a.period_number = %s
                order by s.last_name, s.first_name
                """,
                (attendance_date, class_id, class_id, period_number),
            )
            return cursor.fetchall()


def get_class_attendance_sheet(class_id, academic_year, term, attendance_date, period_number=0):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select s.student_id, s.admision_number, s.first_name, s.last_name,
                       a.attendance_id, a.status, a.absence_reason
                from enrollments e
                join students s on s.student_id=e.student_id
                left join attendance a
                  on a.student_id=s.student_id
                 and a.class_id=e.class_id
                 and a.attendance_date=%s
                 and a.period_number=%s
                 and (
                     a.academic_year is null
                     or (a.academic_year=e.academic_year and a.term=e.term)
                 )
                where e.class_id=%s and e.academic_year=%s and e.term=%s
                order by s.last_name, s.first_name, s.student_id
                """,
                (attendance_date, period_number, class_id, academic_year, term),
            )
            return cursor.fetchall()


def record_class_attendance_sheet(
    class_id, academic_year, term, attendance_date, records, period_number=0
):
    if not records:
        raise ValueError("At least one student attendance status is required.")
    if not isinstance(period_number, int) or isinstance(period_number, bool) or period_number < 0:
        raise ValueError("Period number must be zero (daily) or a positive whole number.")

    student_statuses = {}
    for record in records:
        student_id = record["student_id"]
        status = record["status"]
        absence_reason = _validate_attendance(
            status, period_number, record.get("absence_reason")
        )
        if student_id in student_statuses:
            raise ValueError("A student may appear only once on an attendance sheet.")
        student_statuses[student_id] = (status, absence_reason)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select student_id from enrollments
                where class_id=%s and academic_year=%s and term=%s
                """,
                (class_id, academic_year, term),
            )
            enrolled_students = {row[0] for row in cursor.fetchall()}
            if not enrolled_students:
                raise ValueError("No students are enrolled in this class, year, and term.")
            if set(student_statuses) != enrolled_students:
                raise ValueError("Attendance sheet must include every student enrolled in the class.")

            cursor.executemany(
                """
                insert into attendance
                    (student_id, class_id, attendance_date, period_number, status,
                     absence_reason, academic_year, term)
                values (%s, %s, %s, %s, %s, %s, %s, %s)
                on conflict
                    (student_id, (coalesce(class_id, 0)), attendance_date, period_number)
                do update set
                    status=excluded.status,
                    absence_reason=excluded.absence_reason,
                    academic_year=excluded.academic_year,
                    term=excluded.term,
                    recorded_at=current_timestamp
                """,
                [
                    (
                        student_id, class_id, attendance_date, period_number, status,
                        absence_reason, academic_year, term,
                    )
                    for student_id, (status, absence_reason) in student_statuses.items()
                ],
            )
            return len(student_statuses)


def get_monthly_attendance_report(class_id, academic_year, term, month):
    if month not in range(1, 13):
        raise ValueError("Month must be between 1 and 12.")
    month_start = f"{academic_year:04d}-{month:02d}-01"
    month_end = f"{academic_year:04d}-{month:02d}-{calendar.monthrange(academic_year, month)[1]:02d}"
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select s.student_id, s.admision_number, s.first_name, s.last_name,
                       count(a.attendance_id) as recorded_days,
                       count(a.attendance_id) filter (where a.status='Present') as present_days,
                       count(a.attendance_id) filter (where a.status='Late') as late_days,
                       count(a.attendance_id) filter (where a.status='Absent') as absent_days,
                       count(a.attendance_id) filter (where a.status='Excused') as excused_days,
                       round(
                           100.0 * count(a.attendance_id)
                               filter (where a.status in ('Present', 'Late'))
                           / nullif(count(a.attendance_id)
                               filter (where a.status <> 'Excused'), 0),
                           2
                       ) as attendance_rate
                from enrollments e
                join students s on s.student_id=e.student_id
                left join attendance a
                  on a.student_id=s.student_id
                 and a.class_id=e.class_id
                 and a.period_number=0
                 and a.attendance_date between %s and %s
                 and (
                     a.academic_year is null
                     or (a.academic_year=e.academic_year and a.term=e.term)
                 )
                where e.class_id=%s and e.academic_year=%s and e.term=%s
                group by s.student_id, s.admision_number, s.first_name, s.last_name
                order by s.last_name, s.first_name
                """,
                (month_start, month_end, class_id, academic_year, term),
            )
            return cursor.fetchall()


def get_term_attendance_report(class_id, academic_year, term):
    if term not in (1, 2, 3):
        raise ValueError("Term must be 1, 2, or 3.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select s.student_id, s.admision_number, s.first_name, s.last_name,
                       count(a.attendance_id) as recorded_days,
                       count(a.attendance_id) filter (where a.status='Present') as present_days,
                       count(a.attendance_id) filter (where a.status='Late') as late_days,
                       count(a.attendance_id) filter (where a.status='Absent') as absent_days,
                       count(a.attendance_id) filter (where a.status='Excused') as excused_days,
                       round(
                           100.0 * count(a.attendance_id)
                               filter (where a.status in ('Present', 'Late'))
                           / nullif(count(a.attendance_id)
                               filter (where a.status <> 'Excused'), 0),
                           2
                       ) as attendance_rate
                from enrollments e
                join students s on s.student_id=e.student_id
                left join attendance a
                  on a.student_id=s.student_id
                 and a.class_id=e.class_id
                 and a.period_number=0
                 and a.academic_year=e.academic_year
                 and a.term=e.term
                where e.class_id=%s and e.academic_year=%s and e.term=%s
                group by s.student_id, s.admision_number, s.first_name, s.last_name
                order by s.last_name, s.first_name
                """,
                (class_id, academic_year, term),
            )
            return cursor.fetchall()


def get_student_attendance_rate(student_id, start_date=None, end_date=None, period_number=0):
    if start_date and end_date and start_date > end_date:
        raise ValueError("Start date cannot be after end date.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select count(*) as recorded_days,
                       count(*) filter (where status='Present') as present_days,
                       count(*) filter (where status='Late') as late_days,
                       count(*) filter (where status='Absent') as absent_days,
                       count(*) filter (where status='Excused') as excused_days,
                       round(
                           100.0 * count(*) filter (where status in ('Present', 'Late'))
                           / nullif(count(*) filter (where status <> 'Excused'), 0),
                           2
                       ) as attendance_rate
                from attendance
                where student_id=%s and period_number=%s
                  and (%s::date is null or attendance_date >= %s)
                  and (%s::date is null or attendance_date <= %s)
                """,
                (student_id, period_number, start_date, start_date, end_date, end_date),
            )
            return cursor.fetchone()


def record_conduct_grade(student_id, academic_year, term, grade, remarks=None):
    if term not in (1, 2, 3):
        raise ValueError("Term must be 1, 2, or 3.")
    if grade not in ("A", "B", "C", "D", "E"):
        raise ValueError("Conduct grade must be A, B, C, D, or E.")
    if remarks is not None and not isinstance(remarks, str):
        raise ValueError("Conduct remarks must be text.")
    if remarks is not None:
        remarks = remarks.strip() or None

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select 1
                from enrollments e
                join class_teacher_assignments a
                  on a.class_id=e.class_id
                 and a.academic_year=e.academic_year
                 and a.term=e.term
                 and a.is_form_teacher
                where e.student_id=%s and e.academic_year=%s and e.term=%s
                """,
                (student_id, academic_year, term),
            )
            if cursor.fetchone() is None:
                raise ValueError(
                    "Student must be enrolled in a class with a form teacher for this term."
                )
            cursor.execute(
                """
                insert into conduct_grades
                    (student_id, academic_year, term, grade, remarks)
                values (%s, %s, %s, %s, %s)
                on conflict (student_id, academic_year, term)
                do update set grade=excluded.grade, remarks=excluded.remarks
                returning conduct_grade_id
                """,
                (student_id, academic_year, term, grade, remarks),
            )
            return cursor.fetchone()[0]

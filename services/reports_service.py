"""SQL-based reporting and analytics."""

import csv
import os
from datetime import date

from database.connection import get_connection


def emis_form_a(academic_year=None):
    academic_year = date.today().year if academic_year is None else academic_year
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select staff_count, total_students, male_students, female_students,
                       boarder_students, day_students, commuter_students,
                       average_class_size
                from emis_student_counts_by_year
                where academic_year = %s
                """,
                (academic_year,),
            )
            row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Academic year {academic_year} is not configured.")
    return {
        "academicYear": academic_year,
        "schoolName": os.getenv("SCHOOL_NAME", "").strip(),
        "tscNumber": os.getenv("SCHOOL_TSC_NUMBER", "").strip(),
        "staffCount": row[0],
        "totalStudents": row[1],
        "maleStudents": row[2],
        "femaleStudents": row[3],
        "boarderStudents": row[4],
        "dayStudents": row[5],
        "commuterStudents": row[6],
        "averageClassSize": row[7],
        "infrastructureDetails": "",
    }


def kcse_entry_list(academic_year=None):
    academic_year = date.today().year if academic_year is None else academic_year
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select admision_number, first_name, last_name, date_of_birth,
                       gender, national_id, kemis_number, form_level, stream_name
                from kcse_entry_candidates
                where academic_year = %s
                order by last_name, first_name, admision_number
                """,
                (academic_year,),
            )
            rows = cursor.fetchall()
            if not rows:
                cursor.execute(
                    "select 1 from academic_years where academic_year = %s",
                    (academic_year,),
                )
                if cursor.fetchone() is None:
                    raise ValueError(f"Academic year {academic_year} is not configured.")
    school_name = os.getenv("SCHOOL_NAME", "").strip()
    tsc_number = os.getenv("SCHOOL_TSC_NUMBER", "").strip()
    return {
        "academicYear": academic_year,
        "schoolName": school_name,
        "tscNumber": tsc_number,
        "candidates": [
            {
                "admissionNumber": row[0],
                "firstName": row[1],
                "lastName": row[2],
                "dateOfBirth": row[3],
                "gender": row[4],
                "nationalId": row[5],
                "kemisNumber": row[6],
                "formLevel": row[7],
                "streamName": row[8],
            }
            for row in rows
        ],
    }


def student_summary():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select count(*) as total,
                       count(*) filter (where status='Active') as active,
                       count(*) filter (where gender='male') as male,
                       count(*) filter (where gender='female') as female
                from students
                """
            )
            return cursor.fetchone()


def students_by_status():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "select status, count(*) from students group by status order by status"
            )
            return cursor.fetchall()


def class_statistics():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select c.class_id, c.form_level, c.stream_name,
                       count(distinct e.student_id) as student_count
                from classes c
                left join enrollments e on e.class_id=c.class_id
                group by c.class_id, c.form_level, c.stream_name
                order by c.form_level, c.stream_name
                """
            )
            return cursor.fetchall()


def academic_year_summary():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select e.academic_year,
                       count(distinct e.student_id) as student_count,
                       count(distinct e.class_id) as class_count
                from enrollments e
                group by e.academic_year
                order by e.academic_year desc
                """
            )
            return cursor.fetchall()


def export_csv(path, headers, rows):
    with open(path, "w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerows(
            [
                "'" + value
                if isinstance(value, str)
                and value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@"))
                else value
                for value in row
            ]
            for row in rows
        )

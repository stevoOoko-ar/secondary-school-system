"""SQL-based reporting and analytics."""

import csv

from database.connection import get_connection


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
        writer.writerows(rows)

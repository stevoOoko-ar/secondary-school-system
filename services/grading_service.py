"""Configurable demonstration grading rules."""

from decimal import Decimal, InvalidOperation

from database.connection import get_connection


DEFAULT_THRESHOLDS = (
    (80, "A"),
    (75, "A-"),
    (70, "B+"),
    (65, "B"),
    (60, "B-"),
    (55, "C+"),
    (50, "C"),
    (45, "C-"),
    (40, "D+"),
    (35, "D"),
    (30, "D-"),
    (0, "E"),
)


def get_grade(mark, thresholds=DEFAULT_THRESHOLDS):
    """Return a demonstration grade; not an official Kenyan grading scale."""
    mark = float(mark)
    if mark < 0 or mark > 100:
        raise ValueError("Mark must be between 0 and 100.")
    for minimum, grade in thresholds:
        if mark >= minimum:
            return grade
    return "E"


def calculate_average(marks):
    values = [float(mark) for mark in marks]
    return sum(values) / len(values) if values else 0.0


def _validate_range(minimum_score, maximum_score, grade, remark):
    try:
        minimum = Decimal(str(minimum_score))
        maximum = Decimal(str(maximum_score))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Grade range scores must be valid numbers.") from None
    if not minimum.is_finite() or not maximum.is_finite():
        raise ValueError("Grade range scores must be finite numbers.")
    if minimum < 0 or maximum > 100 or maximum < minimum:
        raise ValueError("Grade range must satisfy 0 <= minimum <= maximum <= 100.")
    if not grade.strip() or not remark.strip():
        raise ValueError("Grade and remark are required.")
    return minimum, maximum


def list_grading_scales():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select grading_scale_id, minimum_score, maximum_score, grade,
                       remark, scale_name
                from grading_scales
                order by scale_name, minimum_score desc, maximum_score desc
                """
            )
            return cursor.fetchall()


def add_grading_scale(
    minimum_score, maximum_score, grade, remark, scale_name="Default"
):
    minimum, maximum = _validate_range(minimum_score, maximum_score, grade, remark)
    if not isinstance(scale_name, str) or not scale_name.strip():
        raise ValueError("Grading scale name is required.")
    scale_name = scale_name.strip()
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select 1 from grading_scales
                where scale_name=%s
                  and minimum_score <= %s and maximum_score >= %s
                """,
                (scale_name, maximum, minimum),
            )
            if cursor.fetchone():
                raise ValueError("Grade ranges may not overlap.")
            cursor.execute(
                "select 1 from grading_scales where scale_name=%s and grade=%s",
                (scale_name, grade.strip()),
            )
            if cursor.fetchone():
                raise ValueError("Grade already exists in this grading scale.")
            cursor.execute(
                """
                insert into grading_scales
                    (minimum_score, maximum_score, grade, remark, scale_name)
                values (%s, %s, %s, %s, %s)
                returning grading_scale_id
                """,
                (minimum, maximum, grade.strip(), remark.strip(), scale_name),
            )
            return cursor.fetchone()[0]


def update_grading_scale(
    scale_id, minimum_score, maximum_score, grade, remark, scale_name="Default"
):
    minimum, maximum = _validate_range(minimum_score, maximum_score, grade, remark)
    if not isinstance(scale_name, str) or not scale_name.strip():
        raise ValueError("Grading scale name is required.")
    scale_name = scale_name.strip()
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select 1 from grading_scales
                where grading_scale_id <> %s
                  and scale_name=%s
                  and minimum_score <= %s and maximum_score >= %s
                """,
                (scale_id, scale_name, maximum, minimum),
            )
            if cursor.fetchone():
                raise ValueError("Grade ranges may not overlap.")
            cursor.execute(
                """
                select 1 from grading_scales
                where grading_scale_id <> %s and scale_name=%s and grade=%s
                """,
                (scale_id, scale_name, grade.strip()),
            )
            if cursor.fetchone():
                raise ValueError("Grade already exists in this grading scale.")
            cursor.execute(
                """
                update grading_scales
                set minimum_score=%s, maximum_score=%s, grade=%s, remark=%s,
                    scale_name=%s
                where grading_scale_id=%s
                """,
                (
                    minimum,
                    maximum,
                    grade.strip(),
                    remark.strip(),
                    scale_name,
                    scale_id,
                ),
            )
            return cursor.rowcount


def delete_grading_scale(scale_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "delete from grading_scales where grading_scale_id=%s",
                (scale_id,),
            )
            return cursor.rowcount


def resolve_grade(mark, cursor, scale_name="Default"):
    cursor.execute(
        """
        select grade, remark
        from grading_scales
        where scale_name=%s and minimum_score <= %s and maximum_score >= %s
        order by minimum_score desc
        limit 1
        """,
        (scale_name, mark, mark),
    )
    result = cursor.fetchone()
    if result is None:
        raise ValueError(f"No grading rule covers the total mark {mark}.")
    return result

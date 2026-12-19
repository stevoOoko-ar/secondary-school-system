"""Student examination results and assessment components."""

import math
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from database.connection import get_connection
from services.grading_service import resolve_grade


VALID_COMPONENT_TYPES = ("CA", "Test", "Exam")
KCSE_GRADE_POINTS = {
    "A": 8,
    "A-": 7,
    "B+": 6,
    "B": 5,
    "B-": 4,
    "C+": 3,
    "C": 2,
    "D": 1,
    "F": 0,
}
KCSE_SUBJECT_COUNT = 7


def calculate_kcse_aggregate(grades):
    """Return best-seven 8-point total and predicted division."""
    grades = tuple(grades)
    unsupported_grades = sorted(
        {str(grade) for grade in grades if grade not in KCSE_GRADE_POINTS}
    )
    if unsupported_grades:
        raise ValueError(
            "KCSE 8-point scale contains unsupported grades: "
            + ", ".join(unsupported_grades)
        )
    points = sorted(
        (KCSE_GRADE_POINTS[grade] for grade in grades),
        reverse=True,
    )[:KCSE_SUBJECT_COUNT]
    aggregate = Decimal(sum(points))
    if len(points) < KCSE_SUBJECT_COUNT:
        return aggregate, "NULL"
    if aggregate >= 49:
        return aggregate, "I"
    if aggregate >= 42:
        return aggregate, "II"
    if aggregate >= 35:
        return aggregate, "III"
    if aggregate >= 28:
        return aggregate, "IV"
    return aggregate, "E"


def _examination_scale(cursor, examination_id):
    cursor.execute(
        "select exam_type::text from examinations where examination_id=%s",
        (examination_id,),
    )
    examination = cursor.fetchone()
    if examination is None:
        raise ValueError("Examination not found.")
    return "KCSE 8-Point" if examination[0] == "KCSE" else "Default"


def _recalculate_exam_aggregates(cursor, examination_id):
    cursor.execute(
        """
        select exam_type::text, academic_year, term
        from examinations where examination_id=%s
        """,
        (examination_id,),
    )
    examination = cursor.fetchone()
    if examination is None:
        raise ValueError("Examination not found.")
    is_kcse = examination[0] == "KCSE"

    cursor.execute(
        """
        select r.student_id, r.marks, r.grade, en.class_id, c.form_level
        from results r
        left join lateral (
            select class_id
            from enrollments
            where student_id=r.student_id
              and academic_year=%s
              and term<=%s
            order by term desc
            limit 1
        ) en on true
        left join classes c on c.class_id=en.class_id
        where r.examination_id=%s
        order by r.student_id
        """,
        (examination[1], examination[2], examination_id),
    )
    summaries = {}
    for student_id, marks, grade, class_id, form_level in cursor.fetchall():
        summary = summaries.setdefault(
            student_id,
            {"marks": [], "grades": [], "class_id": class_id, "form_level": form_level},
        )
        summary["marks"].append(Decimal(str(marks)))
        summary["grades"].append(grade)

    for summary in summaries.values():
        if is_kcse:
            summary["aggregate"], summary["division"] = calculate_kcse_aggregate(
                summary["grades"]
            )
        else:
            average = sum(summary["marks"]) / len(summary["marks"])
            summary["aggregate"] = average.quantize(Decimal("0.01"))
            summary["division"] = "NULL"

    class_groups = {}
    form_groups = {}
    for student_id, summary in summaries.items():
        if summary["class_id"] is not None:
            class_groups.setdefault(summary["class_id"], []).append(student_id)
        if summary["form_level"] is not None:
            form_groups.setdefault(summary["form_level"], []).append(student_id)

    def assign_positions(groups, key):
        for students in groups.values():
            ordered_students = sorted(
                students,
                key=lambda student_id: summaries[student_id]["aggregate"],
                reverse=True,
            )
            positions = {}
            for position, student_id in enumerate(ordered_students, start=1):
                aggregate = summaries[student_id]["aggregate"]
                positions.setdefault(aggregate, position)
            for student_id in students:
                summaries[student_id][key] = positions[summaries[student_id]["aggregate"]]

    assign_positions(class_groups, "class_position")
    assign_positions(form_groups, "form_position")
    cursor.executemany(
        """
        update results
        set aggregate=%s, division=%s::kcse_division,
            class_position=%s, form_position=%s
        where examination_id=%s and student_id=%s
        """,
        [
            (
                summary["aggregate"],
                summary["division"],
                summary.get("class_position"),
                summary.get("form_position"),
                examination_id,
                student_id,
            )
            for student_id, summary in summaries.items()
        ],
    )


def validate_marks(marks):
    try:
        value = float(marks)
    except (TypeError, ValueError):
        raise ValueError("Marks must be a number between 0 and 100.") from None
    if not math.isfinite(value) or value < 0 or value > 100:
        raise ValueError("Marks must be between 0 and 100.")
    return value


def _validate_components(components):
    if not isinstance(components, (list, tuple)) or not components:
        raise ValueError("At least one assessment component is required.")

    normalized = []
    seen = set()
    has_ca = False
    has_exam = False
    total_score = Decimal("0")
    total_maximum = Decimal("0")
    for component in components:
        component_type = component.get("component_type")
        label = component.get("label")
        if component_type not in VALID_COMPONENT_TYPES:
            raise ValueError("Component type must be CA, Test, or Exam.")
        if not isinstance(label, str) or not label.strip():
            raise ValueError("Every assessment component needs a label.")
        key = (component_type, label.strip())
        if key in seen:
            raise ValueError("Assessment component labels must be unique by type.")
        seen.add(key)
        try:
            score = Decimal(str(component.get("score")))
            maximum = Decimal(str(component.get("maximum_score")))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Component scores must be valid numbers.") from None
        if not score.is_finite() or not maximum.is_finite():
            raise ValueError("Component scores must be finite numbers.")
        if score < 0 or maximum <= 0 or score > maximum:
            raise ValueError("Each component must satisfy 0 <= score <= maximum score.")
        normalized.append((component_type, label.strip(), score, maximum))
        total_score += score
        total_maximum += maximum
        has_ca = has_ca or component_type == "CA"
        has_exam = has_exam or component_type == "Exam"

    if not has_ca or not has_exam:
        raise ValueError("A detailed result must include at least one CA and one Exam score.")
    mark = (total_score * Decimal("100") / total_maximum).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return normalized, mark


def _insert_components(cursor, result_id, components):
    cursor.executemany(
        """
        insert into result_components
            (result_id, component_type, label, score, maximum_score)
        values (%s, %s, %s, %s, %s)
        """,
        [
            (result_id, component_type, label, score, maximum)
            for component_type, label, score, maximum in components
        ],
    )


def record_result(student_id, subject_id, examination_id, marks):
    mark = validate_marks(marks)
    with get_connection() as connection:
        with connection.cursor() as cursor:
            scale_name = _examination_scale(cursor, examination_id)
            grade, remark = resolve_grade(mark, cursor, scale_name)
            cursor.execute(
                """
                insert into results
                    (student_id, subject_id, examination_id, marks, grade, remark)
                values (%s, %s, %s, %s, %s, %s)
                returning result_id
                """,
                (student_id, subject_id, examination_id, mark, grade, remark),
            )
            result_id = cursor.fetchone()[0]
            _recalculate_exam_aggregates(cursor, examination_id)
            return result_id


def record_assessment_result(student_id, subject_id, examination_id, components):
    normalized, mark = _validate_components(components)
    with get_connection() as connection:
        with connection.cursor() as cursor:
            scale_name = _examination_scale(cursor, examination_id)
            grade, remark = resolve_grade(mark, cursor, scale_name)
            cursor.execute(
                """
                insert into results
                    (student_id, subject_id, examination_id, marks, grade, remark)
                values (%s, %s, %s, %s, %s, %s)
                returning result_id
                """,
                (student_id, subject_id, examination_id, mark, grade, remark),
            )
            result_id = cursor.fetchone()[0]
            _insert_components(cursor, result_id, normalized)
            _recalculate_exam_aggregates(cursor, examination_id)
            return result_id


def update_result(result_id, marks):
    mark = validate_marks(marks)
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "select result_id from results where result_id=%s",
                (result_id,),
            )
            if cursor.fetchone() is None:
                return 0
            cursor.execute(
                "select 1 from result_components where result_id=%s limit 1",
                (result_id,),
            )
            if cursor.fetchone() is not None:
                raise ValueError(
                    "Detailed results must be updated through their assessment components."
                )
            cursor.execute(
                "select examination_id from results where result_id=%s",
                (result_id,),
            )
            examination = cursor.fetchone()
            if examination is None:
                return 0
            scale_name = _examination_scale(cursor, examination[0])
            grade, remark = resolve_grade(mark, cursor, scale_name)
            cursor.execute(
                """
                update results set marks=%s, grade=%s, remark=%s
                where result_id=%s
                """,
                (mark, grade, remark, result_id),
            )
            updated = cursor.rowcount
            _recalculate_exam_aggregates(cursor, examination[0])
            return updated


def update_assessment_result(result_id, components):
    normalized, mark = _validate_components(components)
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "select examination_id from results where result_id=%s",
                (result_id,),
            )
            examination = cursor.fetchone()
            if examination is None:
                return 0
            scale_name = _examination_scale(cursor, examination[0])
            grade, remark = resolve_grade(mark, cursor, scale_name)
            cursor.execute(
                "delete from result_components where result_id=%s",
                (result_id,),
            )
            _insert_components(cursor, result_id, normalized)
            cursor.execute(
                """
                update results set marks=%s, grade=%s, remark=%s
                where result_id=%s
                """,
                (mark, grade, remark, result_id),
            )
            updated = cursor.rowcount
            _recalculate_exam_aggregates(cursor, examination[0])
            return updated


def get_result_components(result_id=None):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select component_id, result_id, component_type, label,
                       score, maximum_score
                from result_components
                where (%s::integer is null or result_id=%s)
                order by result_id, component_type, label
                """,
                (result_id, result_id),
            )
            return cursor.fetchall()


def get_examination_results(examination_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select r.result_id, s.admision_number, s.first_name, s.last_name,
                       sub.subject_code, sub.subject_name, r.marks, r.grade,
                       r.remark, r.recorded_at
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
                       sub.subject_name, r.marks, r.grade, r.remark, r.recorded_at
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

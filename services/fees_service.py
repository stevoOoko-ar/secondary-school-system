"""Fee structure, assessment, and payment operations."""

from database.connection import get_connection


def create_fee_structure(academic_year, name, amount):
    if academic_year < 2026 or academic_year > 2036:
        raise ValueError("Academic year must be between 2026 and 2036.")
    if amount < 0:
        raise ValueError("Fee amount cannot be negative.")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into fee_structures (academic_year, name, amount)
                values (%s, %s, %s)
                returning fee_structure_id
                """,
                (academic_year, name.strip(), amount),
            )
            return cursor.fetchone()[0]


def assess_fee(student_id, fee_structure_id, amount_due):
    if amount_due < 0:
        raise ValueError("Amount due cannot be negative.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into student_fee_assessments
                    (student_id, fee_structure_id, amount_due)
                values (%s, %s, %s)
                returning assessment_id
                """,
                (student_id, fee_structure_id, amount_due),
            )
            return cursor.fetchone()[0]


def record_payment(assessment_id, amount, payment_method, reference=None):
    if amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into fee_payments
                    (assessment_id, amount, payment_method, reference)
                values (%s, %s, %s, %s)
                returning payment_id
                """,
                (assessment_id, amount, payment_method.strip(), reference),
            )
            return cursor.fetchone()[0]


def get_student_balance(student_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select
                    a.assessment_id,
                    fs.name,
                    a.amount_due,
                    coalesce(sum(p.amount), 0) as paid,
                    a.amount_due - coalesce(sum(p.amount), 0) as balance
                from student_fee_assessments a
                join fee_structures fs on fs.fee_structure_id = a.fee_structure_id
                left join fee_payments p on p.assessment_id = a.assessment_id
                where a.student_id = %s
                group by a.assessment_id, fs.name, a.amount_due
                order by a.assessment_id
                """,
                (student_id,),
            )
            return cursor.fetchall()
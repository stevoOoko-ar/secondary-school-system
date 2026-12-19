"""Fee structure, assessment, and payment operations."""

from decimal import Decimal, InvalidOperation

from database.connection import get_connection

_BURSARY_TYPES = {"Government", "Private", "Challenge", "Talent"}


def _decimal_amount(value, label):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a number.")
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{label} must be a number.") from None
    if not amount.is_finite():
        raise ValueError(f"{label} must be a finite number.")
    return amount


def create_fee_structure(
    academic_year,
    name,
    amount=None,
    term=1,
    boarder_fee=None,
    day_fee=None,
):
    if boarder_fee is None and day_fee is None:
        if amount is None:
            raise ValueError("Provide a general fee amount or both boarder and day fees.")
        boarder_fee = day_fee = _decimal_amount(amount, "Fee amount")
    elif boarder_fee is None or day_fee is None:
        raise ValueError("Both boarder and day fees are required.")
    else:
        boarder_fee = _decimal_amount(boarder_fee, "Boarder fee")
        day_fee = _decimal_amount(day_fee, "Day fee")
    if amount is None:
        amount = max(boarder_fee, day_fee)
    else:
        amount = _decimal_amount(amount, "Fee amount")

    if academic_year < 2026 or academic_year > 2036:
        raise ValueError("Academic year must be between 2026 and 2036.")
    if not isinstance(term, int) or isinstance(term, bool) or term not in (1, 2, 3):
        raise ValueError("Term must be 1, 2, or 3.")
    if min(amount, boarder_fee, day_fee) < 0:
        raise ValueError("Fee amounts cannot be negative.")
    if not name or not name.strip():
        raise ValueError("Fee name is required.")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into academic_years (academic_year)
                values (%s)
                on conflict (academic_year) do nothing
                """,
                (academic_year,),
            )
            cursor.execute(
                """
                insert into fee_structures
                    (academic_year, term, name, amount, boarder_fee, day_fee)
                values (%s, %s, %s, %s, %s, %s)
                returning fee_structure_id
                """,
                (academic_year, term, name.strip(), amount, boarder_fee, day_fee),
            )
            return cursor.fetchone()[0]


def assess_fee(
    student_id,
    fee_structure_id,
    amount_due=None,
    bursary_amount=0,
    sponsor_name=None,
    bursary_type=None,
):
    bursary_amount = _decimal_amount(bursary_amount, "Bursary amount")
    if amount_due is not None:
        amount_due = _decimal_amount(amount_due, "Amount due")
        if amount_due < 0:
            raise ValueError("Amount due cannot be negative.")
    if bursary_amount < 0:
        raise ValueError("Bursary amount cannot be negative.")
    if sponsor_name is not None:
        if not isinstance(sponsor_name, str):
            raise ValueError("Sponsor name must be text.")
        sponsor_name = sponsor_name.strip() or None
        if sponsor_name and len(sponsor_name) > 150:
            raise ValueError("Sponsor name must be 150 characters or fewer.")
    if bursary_type == "":
        bursary_type = None
    if bursary_type is not None and (
        not isinstance(bursary_type, str) or bursary_type not in _BURSARY_TYPES
    ):
        raise ValueError("Bursary type must be Government, Private, Challenge, or Talent.")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select s.boarder_status, fs.boarder_fee, fs.day_fee
                from students s
                join fee_structures fs on fs.fee_structure_id=%s
                join enrollments e
                  on e.student_id=s.student_id
                 and e.academic_year=fs.academic_year
                 and e.term=fs.term
                where s.student_id=%s
                """,
                (fee_structure_id, student_id),
            )
            student_fee = cursor.fetchone()
            if student_fee is None:
                raise ValueError(
                    "Student must be enrolled in the fee structure's academic year and term."
                )
            if amount_due is None:
                amount_due = Decimal(
                    str(student_fee[1] if student_fee[0] == "Boarder" else student_fee[2])
                )
            if amount_due < 0:
                raise ValueError("Amount due cannot be negative.")
            if bursary_amount > amount_due:
                raise ValueError("Bursary amount cannot exceed the fee amount.")
            if bursary_amount > 0 and bursary_type is None:
                raise ValueError("Bursary type is required when a bursary is applied.")
            cursor.execute(
                """
                insert into student_fee_assessments
                    (student_id, fee_structure_id, amount_due, bursary_amount,
                     sponsor_name, bursary_type)
                values (%s, %s, %s, %s, %s, %s)
                returning assessment_id
                """,
                (
                    student_id,
                    fee_structure_id,
                    amount_due,
                    bursary_amount,
                    sponsor_name,
                    bursary_type,
                ),
            )
            return cursor.fetchone()[0]


def record_payment(
    assessment_id,
    amount,
    payment_method,
    reference=None,
    mpesa_receipt_number=None,
):
    amount = _decimal_amount(amount, "Payment amount")
    if amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")
    if mpesa_receipt_number is not None:
        mpesa_receipt_number = mpesa_receipt_number.strip() or None
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select amount_due, bursary_amount
                from student_fee_assessments
                where assessment_id=%s
                for update
                """,
                (assessment_id,),
            )
            assessment = cursor.fetchone()
            if assessment is None:
                raise ValueError("Fee assessment not found.")

            cursor.execute(
                """
                select coalesce(sum(amount), 0)
                from fee_payments
                where assessment_id=%s
                """,
                (assessment_id,),
            )
            amount_due = Decimal(str(assessment[0])) - Decimal(str(assessment[1]))
            paid = Decimal(str(cursor.fetchone()[0]))
            balance = amount_due - paid
            if amount > balance:
                raise ValueError(
                    f"Payment exceeds the remaining balance of {balance:.2f}."
                )

            cursor.execute(
                """
                insert into fee_payments
                    (assessment_id, amount, payment_method, reference,
                     mpesa_receipt_number)
                values (%s, %s, %s, %s, %s)
                returning payment_id
                """,
                (
                    assessment_id,
                    amount,
                    payment_method.strip(),
                    reference,
                    mpesa_receipt_number,
                ),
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
                    a.amount_due - a.bursary_amount - coalesce(sum(p.amount), 0) as balance
                from student_fee_assessments a
                join fee_structures fs on fs.fee_structure_id = a.fee_structure_id
                left join fee_payments p on p.assessment_id = a.assessment_id
                where a.student_id = %s
                group by a.assessment_id, fs.name, a.amount_due, a.bursary_amount
                order by a.assessment_id
                """,
                (student_id,),
            )
            return cursor.fetchall()


def get_fee_balance_report(student_id=None, academic_year=None, term=None):
    if academic_year is not None and (
        not isinstance(academic_year, int)
        or isinstance(academic_year, bool)
        or not 2026 <= academic_year <= 2036
    ):
        raise ValueError("Academic year must be between 2026 and 2036.")
    if term is not None and (
        not isinstance(term, int) or isinstance(term, bool) or term not in (1, 2, 3)
    ):
        raise ValueError("Term must be 1, 2, or 3.")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select s.student_id, s.admision_number, s.first_name, s.last_name,
                       fs.academic_year, fs.term,
                       sum(a.amount_due) as amount_due,
                       sum(a.bursary_amount) as bursary_amount,
                       sum(coalesce(p.amount_paid, 0)) as paid,
                       sum(a.amount_due - a.bursary_amount
                           - coalesce(p.amount_paid, 0)) as balance
                from student_fee_assessments a
                join students s on s.student_id=a.student_id
                join fee_structures fs on fs.fee_structure_id=a.fee_structure_id
                left join (
                    select assessment_id, sum(amount) as amount_paid
                    from fee_payments
                    group by assessment_id
                ) p on p.assessment_id=a.assessment_id
                where (%s::integer is null or s.student_id=%s)
                  and (%s::smallint is null or fs.academic_year=%s)
                  and (%s::smallint is null or fs.term=%s)
                group by s.student_id, s.admision_number, s.first_name, s.last_name,
                         fs.academic_year, fs.term
                order by fs.academic_year desc, fs.term, s.last_name, s.first_name
                """,
                (
                    student_id,
                    student_id,
                    academic_year,
                    academic_year,
                    term,
                    term,
                ),
            )
            return cursor.fetchall()
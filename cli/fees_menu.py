"""Fees CLI submenu."""

from decimal import Decimal

from services.fees_service import (
    assess_fee,
    create_fee_structure,
    get_fee_balance_report,
    record_payment,
)


def fees_menu():
    print("\nFees Management")
    print("1. Create fee structure")
    print("2. Assess a fee")
    print("3. Record payment")
    print("4. Fee balance report")
    print("0. Back")
    choice = input("Select: ").strip()
    try:
        if choice == "1":
            fee_id = create_fee_structure(
                academic_year=int(input("Academic year: ").strip()),
                name=input("Fee name: ").strip(),
                term=int(input("Term (1-3): ").strip()),
                boarder_fee=Decimal(input("Boarder fee: ").strip()),
                day_fee=Decimal(input("Day / commuter fee: ").strip()),
            )
            print("Fee structure created. ID:", fee_id)
        elif choice == "2":
            amount_text = input("Manual fee override (blank uses boarder/day fee): ").strip()
            assessment_id = assess_fee(
                student_id=int(input("Student ID: ").strip()),
                fee_structure_id=int(input("Fee structure ID: ").strip()),
                amount_due=Decimal(amount_text) if amount_text else None,
                bursary_amount=Decimal(input("Bursary amount (default 0): ").strip() or "0"),
                sponsor_name=input("Sponsor name (optional): ").strip() or None,
                bursary_type=input(
                    "Bursary type (Government/Private/Challenge/Talent, optional): "
                ).strip() or None,
            )
            print("Fee assessed. ID:", assessment_id)
        elif choice == "3":
            payment_id = record_payment(
                int(input("Assessment ID: ").strip()),
                Decimal(input("Payment amount: ").strip()),
                input("Payment method: ").strip(),
                input("Reference (optional): ").strip() or None,
                input("M-Pesa receipt number (optional): ").strip() or None,
            )
            print("Payment recorded. ID:", payment_id)
        elif choice == "4":
            year_text = input("Academic year filter (blank for all): ").strip()
            term_text = input("Term filter (1-3, blank for all): ").strip()
            report = get_fee_balance_report(
                academic_year=int(year_text) if year_text else None,
                term=int(term_text) if term_text else None,
            )
            for row in report:
                print(row)
    except Exception as error:
        print("Error:", error)

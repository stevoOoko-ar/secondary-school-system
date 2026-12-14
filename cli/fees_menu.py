"""Fees CLI submenu."""

from services.fees_service import create_fee_structure, assess_fee, record_payment


def fees_menu():
    print("\nFees Management")
    print("1. Create fee structure")
    print("2. Assess a fee")
    print("3. Record payment")
    print("0. Back")
    choice = input("Select: ").strip()
    try:
        if choice == "1":
            fee_id = create_fee_structure(
                int(input("Academic year: ").strip()),
                input("Fee name: ").strip(),
                float(input("Amount: ").strip()),
            )
            print("Fee structure created. ID:", fee_id)
        elif choice == "2":
            assessment_id = assess_fee(
                int(input("Student ID: ").strip()),
                int(input("Fee structure ID: ").strip()),
                float(input("Amount due: ").strip()),
            )
            print("Fee assessed. ID:", assessment_id)
        elif choice == "3":
            payment_id = record_payment(
                int(input("Assessment ID: ").strip()),
                float(input("Payment amount: ").strip()),
                input("Payment method: ").strip(),
                input("Reference (optional): ").strip() or None,
            )
            print("Payment recorded. ID:", payment_id)
    except Exception as error:
        print("Error:", error)

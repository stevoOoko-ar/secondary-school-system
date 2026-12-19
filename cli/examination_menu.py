"""Examination CLI submenu."""

from services.examination_service import create_examination, list_examinations


def examination_menu():
    print("\nExamination Management")
    print("1. Create examination")
    print("2. List examinations")
    print("0. Back")
    choice = input("Select: ").strip()
    try:
        if choice == "1":
            import datetime
            start = datetime.date.fromisoformat(input("Start date (YYYY-MM-DD): ").strip())
            end = datetime.date.fromisoformat(input("End date (YYYY-MM-DD): ").strip())
            exam_id = create_examination(
                input("Exam name: ").strip(),
                int(input("Academic year: ").strip()),
                int(input("Term (1-3): ").strip()),
                start,
                end,
                input("Exam type (Mid-Term, Term-End, Mock-1, Mock-2, KCSE): ").strip(),
            )
            print("Examination created. ID:", exam_id)
        elif choice == "2":
            for row in list_examinations():
                print(row)
    except Exception as error:
        print("Error:", error)

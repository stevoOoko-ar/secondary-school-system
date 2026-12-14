"""Reporting and analytics CLI submenu."""

from services.reports_service import (
    student_summary,
    students_by_status,
    class_statistics,
    academic_year_summary,
)


def reports_menu():
    print("\nReports and Analytics")
    print("1. Student summary")
    print("2. Students by status")
    print("3. Class enrollment statistics")
    print("4. Academic year summary")
    print("0. Back")
    choice = input("Select: ").strip()
    if choice == "1":
        print(student_summary())
    elif choice == "2":
        for row in students_by_status():
            print(row)
    elif choice == "3":
        for row in class_statistics():
            print(row)
    elif choice == "4":
        for row in academic_year_summary():
            print(row)
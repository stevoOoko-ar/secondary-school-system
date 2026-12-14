"""Submenus for core student, guardian, teacher, class, enrollment and subject modules."""

from services import (
    student_service,
    guardian_service,
    teacher_service,
    class_service,
    enrollment_service,
    subject_service,
    allocation_service,
)


def _int(prompt):
    try:
        return int(input(prompt).strip())
    except ValueError:
        print("Enter a whole number.")
        return None


def _date(prompt):
    import datetime
    try:
        return datetime.date.fromisoformat(input(prompt).strip())
    except ValueError:
        print("Enter a valid date in YYYY-MM-DD format.")
        return None


def management_menu(module):
    names = {
        1: "Student",
        2: "Guardian",
        3: "Teacher",
        4: "Class",
        5: "Enrollment",
        6: "Subject",
        7: "Teacher-Subject Allocation",
    }
    print(f"\n{names[module]} Management")
    print("1. Register/Create")
    print("2. List/View")
    print("3. Search")
    print("4. Update/Link")
    print("0. Back")
    choice = input("Select: ").strip()
    try:
        if module == 1 and choice == "1":
            student_id = student_service.register_student(
                input("Admission number: ").strip(),
                input("First name: ").strip(),
                input("Last name: ").strip(),
                _date("Date of birth (YYYY-MM-DD): "),
                input("Gender (male/female): ").strip().lower(),
            )
            print("Student registered. ID:", student_id)
        elif module == 1 and choice == "2":
            for row in student_service.list_students():
                print(row)
        elif module == 2 and choice == "1":
            guardian_id = guardian_service.register_guardian(
                input("First name: ").strip(),
                input("Last name: ").strip(),
                input("Phone number: ").strip(),
                input("Email (optional): ").strip() or None,
            )
            print("Guardian registered. ID:", guardian_id)
        elif module == 2 and choice == "4":
            guardian_service.link_guardian(
                _int("Student ID: "),
                _int("Guardian ID: "),
                input("Relationship: ").strip(),
                input("Primary contact (y/n): ").strip().lower() == "y",
            )
            print("Guardian linked.")
        elif module == 3 and choice == "1":
            teacher_id = teacher_service.register_teacher(
                input("Employee number: ").strip(),
                input("First name: ").strip(),
                input("Last name: ").strip(),
                input("Email (optional): ").strip() or None,
                input("Phone (optional): ").strip() or None,
                _date("Employment date (YYYY-MM-DD): "),
            )
            print("Teacher registered. ID:", teacher_id)
        elif module == 3 and choice == "2":
            for row in teacher_service.list_teachers():
                print(row)
        elif module == 4 and choice == "1":
            class_id = class_service.create_class(
                _int("Form level (1-4): "),
                input("Stream name: ").strip(),
            )
            print("Class created. ID:", class_id)
        elif module == 4 and choice == "2":
            for row in class_service.list_classes():
                print(row)
        elif module == 5 and choice == "1":
            enrollment_id = enrollment_service.enroll_student(
                _int("Student ID: "),
                _int("Class ID: "),
                _int("Academic year: "),
            )
            print("Student enrolled. ID:", enrollment_id)
        elif module == 5 and choice == "4":
            rows = enrollment_service.transfer_student(
                _int("Student ID: "),
                _int("New class ID: "),
                _int("Academic year: "),
            )
            print("Transfer updated." if rows else "No enrollment found.")
        elif module == 6 and choice == "1":
            subject_id = subject_service.register_subject(
                input("Subject code: ").strip(),
                input("Subject name: ").strip(),
            )
            print("Subject registered. ID:", subject_id)
        elif module == 6 and choice == "2":
            for row in subject_service.list_subjects():
                print(row)
        elif module == 7 and choice == "1":
            allocation_service.assign_subject(
                _int("Teacher ID: "),
                _int("Subject ID: "),
            )
            print("Subject assigned.")
        elif module == 7 and choice == "4":
            rows = allocation_service.remove_assignment(
                _int("Teacher ID: "),
                _int("Subject ID: "),
            )
            print("Assignment removed." if rows else "Assignment not found.")
        else:
            print("Selection not implemented or no action selected.")
    except Exception as error:
        print("Error:", error)

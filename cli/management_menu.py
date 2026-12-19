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


def _optional_date(prompt):
    value = input(prompt).strip()
    if not value:
        return None
    import datetime
    try:
        return datetime.date.fromisoformat(value)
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
        7: "Teacher and Class Academic Allocation",
    }
    print(f"\n{names[module]} Management")
    print("1. Register/Create")
    print("2. List/View")
    print("3. Search")
    print("4. Update/Link")
    print("5. update student status")
    print("6. get student profile")
    print("7. upsert student profile")
    print("8. get student guardian")
    print("9. set teacher status")
    #print("10. search class")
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
                input("Home address (optional): ").strip() or None,
                input("Phone number (optional): ").strip() or None,
                input("Email (optional): ").strip() or None,
                input("National ID (7-15 digits, optional): ").strip() or None,
                input("KEMIS number (optional): ").strip() or None,
                input("Boarder status (Boarder/Day/Commuter, default Day): ").strip() or "Day",
                input("Blood group (optional, e.g. O+): ").strip() or None,
                input("Home county (optional): ").strip() or None,
                input("Home subcounty (optional): ").strip() or None,
            )
            print("Student registered. ID:", student_id)
        elif module == 1 and choice == "2":
            for row in student_service.list_students():
                print(row)

        elif module == 1 and choice == "3":
            search_text = input("enter the search text: ")
            boarder_status = input(
                "Filter by boarder status (Boarder/Day/Commuter, blank for all): "
            ).strip() or None
            results = student_service.search_students(search_text, boarder_status)
            for result in results:
                print(result)

        elif module == 1 and choice == "4":
            # update_student(student_id, first_name, last_name, date_of_birth, gender)

            student_id = int(input("enter student id to update: "))
            
            first_name = input("enter first name: ")
            last_name = input("enter last name: ")
            date_of_birth = _date("Date of birth (YYYY-MM-DD): ")
            gender = input("enter gender: ").strip().lower()

            updated = student_service.update_student(
                student_id, first_name, last_name, date_of_birth, gender,
                input("Home address (optional): ").strip() or None,
                input("Phone number (optional): ").strip() or None,
                input("Email (optional): ").strip() or None,
                input("National ID (7-15 digits, optional): ").strip() or None,
                input("KEMIS number (optional): ").strip() or None,
                input("Boarder status (Boarder/Day/Commuter): ").strip() or "Day",
                input("Blood group (optional, e.g. O+): ").strip() or None,
                input("Home county (optional): ").strip() or None,
                input("Home subcounty (optional): ").strip() or None,
            )

            print(updated)

        elif module == 1 and choice == "5":
            student_id = int(input("enter student id: "))
            status = input("enter status: ")

            updated_status = student_service.set_student_status(student_id, status)

            print(f"update made successfully: {updated_status}")

        elif module == 1 and choice == "6":
            print("student profile")

            student_id = int(input("enter student id: "))

            student_profile = student_service.get_student_profile(student_id)

            if student_profile is None:
                print("no items ")

            else:
                print(student_profile)

            print("executed successfully")

        elif module == 1 and choice == "7":
            print("upsert student profile")

            student_id = int(input("enter student id: "))
            medical_notes = input("enter medical notes: ")

            updated_status = student_service.upsert_student_profile(student_id, medical_notes)

            print("executed successfully")


        elif module == 2 and choice == "1":
            guardian_id = guardian_service.register_guardian(
                input("First name: ").strip(),
                input("Last name: ").strip(),
                input("Phone number: ").strip(),
                input("Email (optional): ").strip() or None,
            )
            print("Guardian registered. ID:", guardian_id)

        elif module == 2 and choice == "2":
            for row in guardian_service.list_guardians():
                print(row)
#
        elif module == 2 and choice == "3":
            print("search guardian")

            search_text = input("enter a search text: ")

            results = guardian_service.search_guardians(search_text)

            for result in results:
                print(result)

            print("executed successfully")

        elif module == 2 and choice == "4":
            guardian_service.link_guardian(
                _int("Student ID: "),
                _int("Guardian ID: "),
                input("Relationship: ").strip(),
                input("Primary contact (y/n): ").strip().lower() == "y",
                input("Communication preference (SMS/Email/Both, default SMS): ").strip() or "SMS",
                input("Opt in to examination results notifications (y/n): ").strip().lower() == "y",
            )
            print("Guardian linked.")

        elif module == 2 and choice == "8":
            print("student guardian")
           
            student_id = int(input("enter the student for whom you want to obtain the guardian: "))

            guardians = guardian_service.get_student_guardians(student_id)

            for guardian in guardians:
                print(guardian)

            print("executed successfully")


           
       # register teacher
        elif module == 3 and choice == "1":
            teacher_id = teacher_service.register_teacher(
                input("Employee number: ").strip(),
                input("First name: ").strip(),
                input("Last name: ").strip(),
                input("Email (optional): ").strip() or None,
                input("Phone (optional): ").strip() or None,
                _date("Employment date (YYYY-MM-DD): "),
                input("TSC number: ").strip(),
                input("Qualification: ").strip(),
            )
            print("Teacher registered. ID:", teacher_id)

        # list tearchers
        elif module == 3 and choice == "2":
            count = 0
            for row in teacher_service.list_teachers():
               
                print(row)

        elif module == 3 and choice == "3":
            qualification_id = teacher_service.add_qualification(
                _int("Teacher ID: "),
                input("Qualification: ").strip(),
                _int("Subject ID (optional, enter 0 to skip): ") or None,
                input("Awarding institution (optional): ").strip() or None,
                _optional_date("Date obtained (YYYY-MM-DD, optional): "),
            )
            print("Qualification recorded. ID:", qualification_id)

        elif module == 3 and choice == "4":
            for row in teacher_service.list_qualifications():
                print(row)

        # teacher status
        elif module == 3 and choice == "9":
            print("teacher status")
            teacher_id = int(input("enter teacher id: "))
            is_active = input("set active: ")

            set_status = teacher_service.set_teacher_active(teacher_id, is_active)

            print(set_status)
    
        # add a class
        elif module == 4 and choice == "1":
            class_id = class_service.create_class(
                _int("Form level (1-4): "),
                input("Stream name: ").strip(),
            )
            print("Class created. ID:", class_id)

        
        elif module == 4 and choice == "2":
            for row in class_service.list_classes():
                print(row)

        elif module == 4 and choice == "3":
            #search_classes(form_level=None, stream_name=None)
            form_level = input("enter form level: ")
            stream_name = input("enter stream name: ")

            searched_classes = class_service.search_classes(form_level, stream_name)

            for searched_class in searched_classes:
                print(searched_class)

            print("executed")

        elif module == 4 and choice == "4":
            class_id = _int("Class ID: ")
            teacher_id = _int("Form teacher ID: ")
            academic_year = _int("Academic year: ")
            term = _int("Term (1-3): ")
            allocation_service.assign_class_teacher(
                class_id, teacher_id, academic_year, term
            )
            print("Form teacher assigned.")

        elif module == 5 and choice == "1":
            enrollment_id = enrollment_service.enroll_student(
                _int("Student ID: "),
                _int("Class ID: "),
                _int("Academic year: "),
                _int("Term (1-3): "),
            )
            print("Student enrolled. ID:", enrollment_id)
        elif module == 5 and choice == "4":
            rows = enrollment_service.transfer_student(
                _int("Student ID: "),
                _int("New class ID: "),
                _int("Academic year: "),
                _int("Term (1-3): "),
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
        elif module == 7 and choice == "3":
            class_subject_id = allocation_service.assign_class_subject(
                _int("Class ID: "),
                _int("Subject ID: "),
                _int("Teacher ID: "),
                _int("Academic year: "),
                _int("Term (1-3): "),
                _int("Weekly periods: "),
            )
            print("Subject assigned to class. ID:", class_subject_id)
        elif module == 7 and choice == "2":
            for row in allocation_service.list_class_subjects():
                print(row)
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

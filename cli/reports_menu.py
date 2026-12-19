"""Reporting and analytics CLI submenu."""

from services.reports_service import (
    emis_form_a,
    export_csv,
    kcse_entry_list,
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
    print("5. Export EMIS Form A CSV")
    print("6. Export KCSE entry list CSV")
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
    elif choice in ("5", "6"):
        year_text = input("Academic year (blank for current year): ").strip()
        academic_year = int(year_text) if year_text else None
        if choice == "5":
            report = emis_form_a(academic_year)
            headers = [
                "School Name", "TSC No.", "Staff Count", "Total Students",
                "Male Students", "Female Students", "Boarders", "Day Students",
                "Commuters", "Average Class Size", "Infrastructure Details",
            ]
            rows = [[
                report["schoolName"], report["tscNumber"], report["staffCount"],
                report["totalStudents"], report["maleStudents"],
                report["femaleStudents"], report["boarderStudents"],
                report["dayStudents"], report["commuterStudents"],
                report["averageClassSize"], report["infrastructureDetails"],
            ]]
            year = report["academicYear"]
            if not report["schoolName"] or not report["tscNumber"]:
                print("Warning: set SCHOOL_NAME and SCHOOL_TSC_NUMBER to complete school details.")
        else:
            report = kcse_entry_list(academic_year)
            candidates = report["candidates"]
            headers = [
                "School Name", "TSC No.", "Exam Year", "Admission Number",
                "First Name", "Last Name", "Date of Birth", "Gender",
                "National ID", "KEMIS Number", "Form", "Stream",
            ]
            rows = [[
                report["schoolName"], report["tscNumber"],
                report["academicYear"], candidate["admissionNumber"],
                candidate["firstName"], candidate["lastName"],
                candidate["dateOfBirth"], candidate["gender"],
                candidate["nationalId"], candidate["kemisNumber"],
                candidate["formLevel"], candidate["streamName"],
            ] for candidate in candidates]
            year = report["academicYear"]
            if not report["schoolName"] or not report["tscNumber"]:
                print("Warning: set SCHOOL_NAME and SCHOOL_TSC_NUMBER to complete school details.")
            if not candidates:
                print(f"No Form 4 candidates found for {year}.")
        filename = f"{'emis-form-a' if choice == '5' else 'kcse-entry-list'}-{year}.csv"
        path = input(f"CSV file path [{filename}]: ").strip() or filename
        export_csv(path, headers, rows)
        print(f"CSV exported to {path}.")
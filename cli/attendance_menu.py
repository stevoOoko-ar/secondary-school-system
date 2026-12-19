"""Attendance CLI submenu."""

from services.attendance_service import (
    get_attendance_for_date,
    get_class_attendance_sheet,
    get_monthly_attendance_report,
    get_student_attendance_rate,
    get_term_attendance_report,
    record_conduct_grade,
    record_attendance,
    record_class_attendance_sheet,
)


def attendance_menu():
    print("\nAttendance Management")
    print("1. Record attendance")
    print("2. View attendance for date")
    print("3. Create class attendance sheet")
    print("4. Monthly class report")
    print("5. Individual student attendance rate")
    print("6. Term class report")
    print("7. Record conduct grade")
    print("0. Back")
    choice = input("Select: ").strip()
    try:
        if choice == "1":
            import datetime
            attendance_date = datetime.date.fromisoformat(
                input("Date (YYYY-MM-DD): ").strip()
            )
            status = input("Status (Present/Absent/Late/Excused): ").strip()
            absence_reason = (
                input("Absence reason (optional): ").strip()
                if status in ("Absent", "Excused")
                else ""
            )
            attendance_id = record_attendance(
                int(input("Student ID: ").strip()),
                attendance_date,
                status,
                int(input("Class ID: ").strip()),
                int(input("Period (0 = daily): ").strip() or "0"),
                absence_reason,
                int(input("Academic year: ").strip()),
                int(input("Term (1-3): ").strip()),
            )
            print("Attendance recorded. ID:", attendance_id)
        elif choice == "2":
            import datetime
            rows = get_attendance_for_date(
                datetime.date.fromisoformat(input("Date (YYYY-MM-DD): ").strip())
            )
            for row in rows:
                print(row)
        elif choice == "3":
            import datetime
            class_id = int(input("Class ID: ").strip())
            academic_year = int(input("Academic year: ").strip())
            term = int(input("Term (1-3): ").strip())
            attendance_date = datetime.date.fromisoformat(
                input("Date (YYYY-MM-DD): ").strip()
            )
            period_number = int(input("Period (0 = daily): ").strip() or "0")
            sheet = get_class_attendance_sheet(
                class_id, academic_year, term, attendance_date, period_number
            )
            records = []
            for row in sheet:
                status = input(
                    f"{row[2]} {row[3]} ({row[1]}) status: "
                ).strip()
                absence_reason = (
                    input("  Absence reason (optional): ").strip()
                    if status in ("Absent", "Excused")
                    else ""
                )
                records.append(
                    {
                        "student_id": row[0],
                        "status": status,
                        "absence_reason": absence_reason,
                    }
                )
            count = record_class_attendance_sheet(
                class_id, academic_year, term, attendance_date, records, period_number
            )
            print(f"Attendance recorded for {count} students.")
        elif choice == "4":
            rows = get_monthly_attendance_report(
                int(input("Class ID: ").strip()),
                int(input("Academic year: ").strip()),
                int(input("Term (1-3): ").strip()),
                int(input("Month (1-12): ").strip()),
            )
            for row in rows:
                print(row)
        elif choice == "5":
            import datetime
            student_id = int(input("Student ID: ").strip())
            start_text = input("Start date (YYYY-MM-DD, optional): ").strip()
            end_text = input("End date (YYYY-MM-DD, optional): ").strip()
            start_date = datetime.date.fromisoformat(start_text) if start_text else None
            end_date = datetime.date.fromisoformat(end_text) if end_text else None
            period_number = int(input("Period (0 = daily): ").strip() or "0")
            print(
                get_student_attendance_rate(
                    student_id, start_date, end_date, period_number
                )
            )
        elif choice == "6":
            for row in get_term_attendance_report(
                int(input("Class ID: ").strip()),
                int(input("Academic year: ").strip()),
                int(input("Term (1-3): ").strip()),
            ):
                print(row)
        elif choice == "7":
            conduct_grade_id = record_conduct_grade(
                int(input("Student ID: ").strip()),
                int(input("Academic year: ").strip()),
                int(input("Term (1-3): ").strip()),
                input("Conduct grade (A-E): ").strip().upper(),
                input("Remarks (optional): ").strip(),
            )
            print("Conduct grade recorded. ID:", conduct_grade_id)
    except Exception as error:
        print("Error:", error)

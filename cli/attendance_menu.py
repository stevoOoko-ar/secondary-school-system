"""Attendance CLI submenu."""

from services.attendance_service import record_attendance, get_attendance_for_date


def attendance_menu():
    print("\nAttendance Management")
    print("1. Record attendance")
    print("2. View attendance for date")
    print("0. Back")
    choice = input("Select: ").strip()
    try:
        if choice == "1":
            import datetime
            attendance_id = record_attendance(
                int(input("Student ID: ").strip()),
                datetime.date.fromisoformat(input("Date (YYYY-MM-DD): ").strip()),
                input("Status (Present/Absent/Late/Excused): ").strip(),
            )
            print("Attendance recorded. ID:", attendance_id)
        elif choice == "2":
            import datetime
            rows = get_attendance_for_date(
                datetime.date.fromisoformat(input("Date (YYYY-MM-DD): ").strip())
            )
            for row in rows:
                print(row)
    except Exception as error:
        print("Error:", error)

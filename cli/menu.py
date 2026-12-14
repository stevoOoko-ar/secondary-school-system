"""Main numbered CLI menu."""

def _read_choice(prompt, maximum):
    while True:
        value = input(prompt).strip()
        if value.isdigit() and 0 <= int(value) <= maximum:
            return int(value)
        print("Invalid selection. Please enter a valid menu number.")


def main_menu():
    while True:
        print("""
========================================
   KENYAN SECONDARY SCHOOL MANAGEMENT SYSTEM
========================================
1. Student Management
2. Guardian Management
3. Teacher Management
4. Class Management
5. Enrollment Management
6. Subject Management
7. Teacher-Subject Allocation
8. Attendance Management
9. Examination Management
10. Results Management
11. Fees Management
12. Reports and Analytics
13. Database Status
0. Exit
""")
        choice = _read_choice("Select an option: ", 13)
        if choice == 0:
            print("Goodbye.")
            return
        if choice == 13:
            from main import check_database_status
            check_database_status()
        elif choice == 8:
            from cli.attendance_menu import attendance_menu
            attendance_menu()
        elif choice == 9:
            from cli.examination_menu import examination_menu
            examination_menu()
        elif choice == 10:
            from cli.results_menu import results_menu
            results_menu()
        elif choice == 11:
            from cli.fees_menu import fees_menu
            fees_menu()
        elif choice == 12:
            from cli.reports_menu import reports_menu
            reports_menu()
        elif choice in (1, 2, 3, 4, 5, 6, 7):
            from cli.management_menu import management_menu
            management_menu(choice)
        else:
            print("Module unavailable.")
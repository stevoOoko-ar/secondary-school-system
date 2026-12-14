"""Results CLI submenu."""

from services.result_service import record_result, update_result, get_examination_results


def results_menu():
    print("\nResults Management")
    print("1. Record marks")
    print("2. Update marks")
    print("3. View examination results")
    print("0. Back")
    choice = input("Select: ").strip()
    try:
        if choice == "1":
            result_id = record_result(
                int(input("Student ID: ").strip()),
                int(input("Subject ID: ").strip()),
                int(input("Examination ID: ").strip()),
                float(input("Marks: ").strip()),
            )
            print("Result recorded. ID:", result_id)
        elif choice == "2":
            rows = update_result(
                int(input("Result ID: ").strip()),
                float(input("New marks: ").strip()),
            )
            print("Result updated." if rows else "Result not found.")
        elif choice == "3":
            rows = get_examination_results(
                int(input("Examination ID: ").strip())
            )
            for row in rows:
                print(row)
    except Exception as error:
        print("Error:", error)

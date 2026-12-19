"""Results CLI submenu."""

from services.grading_service import add_grading_scale, list_grading_scales
from services.result_service import (
    get_examination_results,
    record_assessment_result,
    update_result,
)


def results_menu():
    print("\nResults Management")
    print("1. Record marks")
    print("2. Update marks")
    print("3. View examination results")
    print("4. List grading rules")
    print("5. Add grading rule")
    print("0. Back")
    choice = input("Select: ").strip()
    try:
        if choice == "1":
            components = [
                {
                    "component_type": "CA",
                    "label": "Continuous assessment",
                    "score": float(input("CA score: ").strip()),
                    "maximum_score": float(input("CA maximum score: ").strip()),
                },
                {
                    "component_type": "Exam",
                    "label": "Final examination",
                    "score": float(input("Exam score: ").strip()),
                    "maximum_score": float(input("Exam maximum score: ").strip()),
                },
            ]
            test_score = input("Optional test score (blank to skip): ").strip()
            test_maximum = input("Optional test maximum (blank to skip): ").strip()
            if test_score or test_maximum:
                components.append(
                    {
                        "component_type": "Test",
                        "label": "Additional test",
                        "score": float(test_score),
                        "maximum_score": float(test_maximum),
                    }
                )
            result_id = record_assessment_result(
                int(input("Student ID: ").strip()),
                int(input("Subject ID: ").strip()),
                int(input("Examination ID: ").strip()),
                components,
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
        elif choice == "4":
            for row in list_grading_scales():
                print(row)
        elif choice == "5":
            scale_name = input("Grading scale name (default Default): ").strip()
            rule_id = add_grading_scale(
                float(input("Minimum score: ").strip()),
                float(input("Maximum score: ").strip()),
                input("Grade: ").strip(),
                input("Remark: ").strip(),
                scale_name or "Default",
            )
            print("Grading rule added. ID:", rule_id)
    except Exception as error:
        print("Error:", error)

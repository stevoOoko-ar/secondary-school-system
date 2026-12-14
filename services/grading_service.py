"""Configurable demonstration grading rules."""

DEFAULT_THRESHOLDS = (
    (80, "A"),
    (75, "A-"),
    (70, "B+"),
    (65, "B"),
    (60, "B-"),
    (55, "C+"),
    (50, "C"),
    (45, "C-"),
    (40, "D+"),
    (35, "D"),
    (30, "D-"),
    (0, "E"),
)


def get_grade(mark, thresholds=DEFAULT_THRESHOLDS):
    """Return a demonstration grade; not an official Kenyan grading scale."""
    mark = float(mark)
    if mark < 0 or mark > 100:
        raise ValueError("Mark must be between 0 and 100.")
    for minimum, grade in thresholds:
        if mark >= minimum:
            return grade
    return "E"


def calculate_average(marks):
    values = [float(mark) for mark in marks]
    return sum(values) / len(values) if values else 0.0

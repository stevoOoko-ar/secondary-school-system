"""Teacher entity representation."""

from dataclasses import dataclass
from datetime import date


@dataclass
class Teacher:
    teacher_id: int
    employee_number: str
    first_name: str
    last_name: str
    email: str | None
    phone_number: str | None
    employment_date: date
    is_active: bool
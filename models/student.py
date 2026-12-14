"""Student entity representation."""

from dataclasses import dataclass
from datetime import date


@dataclass
class Student:
    student_id: int
    admision_number: str
    first_name: str
    last_name: str
    date_of_birth: date
    gender: str
    admision_date: date
    status: str
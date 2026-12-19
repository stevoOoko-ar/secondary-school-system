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
    address: str | None = None
    phone_number: str | None = None
    email: str | None = None
    national_id: str | None = None
    kemis_number: str | None = None
    boarder_status: str = "Day"
    blood_group: str | None = None
    home_county: str | None = None
    home_subcounty: str | None = None
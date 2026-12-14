"""Examination entity representation."""

from dataclasses import dataclass
from datetime import date


@dataclass
class Examination:
    examination_id: int
    exam_name: str
    academic_year: int
    term: int
    start_date: date
    end_date: date
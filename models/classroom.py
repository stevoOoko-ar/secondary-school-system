"""Class entity representation."""

from dataclasses import dataclass


@dataclass
class Classroom:
    class_id: int
    form_level: int
    stream_name: str
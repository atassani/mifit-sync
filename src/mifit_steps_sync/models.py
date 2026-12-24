from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class StepDay:
    day: date
    steps: int


@dataclass(frozen=True)
class WeeklyTotal:
    monday: date
    sunday: date
    steps: int
    source_days: int


@dataclass(frozen=True)
class SheetWeek:
    row: int
    month_label: str
    week_number: str
    monday: date
    stored_steps: int | None


@dataclass(frozen=True)
class PlannedUpdate:
    row: int
    monday: date
    sunday: date
    steps: int
    source_days: int

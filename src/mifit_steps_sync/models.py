from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class StepDay:
    day: date
    steps: int


@dataclass(frozen=True)
class SheetDay:
    row: int
    day: date
    stored_steps: int | None
    has_formula: bool = False

    @property
    def can_fill(self) -> bool:
        return self.stored_steps is None and not self.has_formula


@dataclass(frozen=True)
class PlannedUpdate:
    row: int
    day: date
    steps: int

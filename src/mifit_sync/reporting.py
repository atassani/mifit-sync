from __future__ import annotations

from collections.abc import Iterable
from typing import TextIO

from .models import PlannedUpdate


def print_updates(updates: Iterable[PlannedUpdate], out: TextIO, steps_column: str) -> None:
    for item in updates:
        print(
            f"{steps_column}{item.row}: {item.day.isoformat()} -> {item.steps} steps",
            file=out,
        )

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date

from .models import PlannedUpdate, SheetDay
from .weekly import latest_completed_day


def plan_blank_day_updates(
    sheet_days: Iterable[SheetDay],
    steps: Mapping[date, int],
    *,
    today: date,
) -> tuple[list[PlannedUpdate], list[str]]:
    cutoff = latest_completed_day(today)
    updates: list[PlannedUpdate] = []
    skipped: list[str] = []

    for day in sheet_days:
        if day.day > cutoff or not day.can_fill:
            continue
        if day.day not in steps:
            skipped.append(f"row {day.row}: no Mi Fitness data for {day.day.isoformat()}")
            continue
        updates.append(
            PlannedUpdate(
                row=day.row,
                day=day.day,
                steps=steps[day.day],
            )
        )
    return updates, skipped

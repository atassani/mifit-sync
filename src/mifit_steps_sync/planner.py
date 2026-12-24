from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta

from .models import PlannedUpdate, SheetWeek, WeeklyTotal
from .weekly import latest_completed_sunday


def plan_blank_week_updates(
    sheet_weeks: Iterable[SheetWeek],
    totals: dict[date, WeeklyTotal],
    *,
    today: date,
    require_seven_days: bool = True,
) -> tuple[list[PlannedUpdate], list[str]]:
    cutoff = latest_completed_sunday(today)
    updates: list[PlannedUpdate] = []
    skipped: list[str] = []

    for week in sheet_weeks:
        sunday = week.monday + timedelta(days=6)
        if sunday > cutoff or week.stored_steps is not None:
            continue
        total = totals.get(week.monday)
        if total is None:
            skipped.append(f"row {week.row}: no Mi Fitness data for {week.monday.isoformat()}")
            continue
        if require_seven_days and total.source_days != 7:
            skipped.append(
                f"row {week.row}: only {total.source_days}/7 Mi Fitness days for "
                f"{week.monday.isoformat()}"
            )
            continue
        updates.append(
            PlannedUpdate(
                row=week.row,
                monday=week.monday,
                sunday=sunday,
                steps=total.steps,
                source_days=total.source_days,
            )
        )
    return updates, skipped

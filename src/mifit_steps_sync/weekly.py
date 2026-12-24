from __future__ import annotations

import json
import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .models import SheetWeek, StepDay, WeeklyTotal

GOOGLE_SHEETS_EPOCH = date(1899, 12, 30)


def week_monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def latest_completed_sunday(today: date) -> date:
    """Return the Sunday before the current Monday.

    This deliberately excludes the current week when run on a Sunday.
    """

    return week_monday(today) - timedelta(days=1)


def load_step_days(path: Path) -> list[StepDay]:
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)

    records = payload.get("records")
    if not isinstance(records, list):
        raise ValueError(f"{path} does not contain a records list")

    result: list[StepDay] = []
    seen: set[date] = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"record {index} is not an object")
        try:
            day = date.fromisoformat(str(record["date"]))
            steps = int(record["steps"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"record {index} has an invalid date or steps value") from exc
        if day in seen:
            raise ValueError(f"duplicate Mi Fitness date: {day.isoformat()}")
        if steps < 0:
            raise ValueError(f"negative steps for {day.isoformat()}")
        seen.add(day)
        result.append(StepDay(day=day, steps=steps))
    return result


def aggregate_weeks(days: Iterable[StepDay]) -> dict[date, WeeklyTotal]:
    buckets: dict[date, list[StepDay]] = defaultdict(list)
    seen: set[date] = set()
    for item in days:
        if item.day in seen:
            raise ValueError(f"duplicate step day: {item.day.isoformat()}")
        seen.add(item.day)
        buckets[week_monday(item.day)].append(item)

    return {
        monday: WeeklyTotal(
            monday=monday,
            sunday=monday + timedelta(days=6),
            steps=sum(item.steps for item in items),
            source_days=len(items),
        )
        for monday, items in buckets.items()
    }


def parse_google_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return GOOGLE_SHEETS_EPOCH + timedelta(days=int(value))

    text = str(value).strip()
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            pass
    raise ValueError(f"unsupported Google Sheets date: {value!r}")


def parse_optional_steps(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("a boolean is not a step count")
    if isinstance(value, (int, float)):
        return int(value)

    text = str(value).strip()
    if not text:
        return None
    normalized = re.sub(r"[\s.,]", "", text)
    if not re.fullmatch(r"-?\d+", normalized):
        raise ValueError(f"unsupported step count: {value!r}")
    return int(normalized)


def parse_sheet_rows(values: Sequence[Sequence[Any]], header_rows: int = 1) -> list[SheetWeek]:
    weeks: list[SheetWeek] = []
    for zero_index, source_row in enumerate(values[header_rows:], start=header_rows):
        row_number = zero_index + 1
        row = list(source_row) + [""] * max(0, 4 - len(source_row))
        if not any(value not in (None, "") for value in row[:4]):
            continue
        if row[2] in (None, ""):
            raise ValueError(f"row {row_number}: column C (Monday) is blank")
        monday = parse_google_date(row[2])
        if monday.weekday() != 0:
            raise ValueError(f"row {row_number}: {monday.isoformat()} is not a Monday")
        weeks.append(
            SheetWeek(
                row=row_number,
                month_label=str(row[0]).strip(),
                week_number=str(row[1]).strip(),
                monday=monday,
                stored_steps=parse_optional_steps(row[3]),
            )
        )
    return weeks

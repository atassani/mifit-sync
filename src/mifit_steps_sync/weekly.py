from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .models import SheetDay, StepDay

GOOGLE_SHEETS_EPOCH = date(1899, 12, 30)


def week_monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


def latest_completed_day(today: date) -> date:
    """Return yesterday, the most recent completed calendar day."""
    return today - timedelta(days=1)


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


def index_step_days(days: Iterable[StepDay]) -> dict[date, int]:
    result: dict[date, int] = {}
    for item in days:
        if item.day in result:
            raise ValueError(f"duplicate step day: {item.day.isoformat()}")
        if item.steps < 0:
            raise ValueError(f"negative steps for {item.day.isoformat()}")
        result[item.day] = item.steps
    return result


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
        if int(value) != value or value < 0:
            raise ValueError(f"invalid daily step count: {value!r}")
        return int(value)

    text = str(value).strip()
    if not text:
        return None
    normalized = re.sub(r"[\s.,]", "", text)
    if not re.fullmatch(r"\d+", normalized):
        raise ValueError(f"unsupported step count: {value!r}")
    return int(normalized)


def parse_sheet_rows(values: Sequence[Sequence[Any]], first_row: int = 1) -> list[SheetDay]:
    days: list[SheetDay] = []
    seen: set[date] = set()
    for row_number, source_row in enumerate(values, start=first_row):
        row = list(source_row) + [""] * max(0, 2 - len(source_row))
        if not any(value not in (None, "") for value in row[:2]):
            continue
        if row[0] in (None, ""):
            raise ValueError(f"row {row_number}: configured day column is blank")
        try:
            day = parse_google_date(row[0])
            stored_steps = parse_optional_steps(row[1])
        except ValueError as exc:
            raise ValueError(f"row {row_number}: {exc}") from exc
        if day in seen:
            raise ValueError(f"row {row_number}: duplicate sheet date {day.isoformat()}")
        seen.add(day)
        days.append(SheetDay(row=row_number, day=day, stored_steps=stored_steps))
    return days

from __future__ import annotations

from datetime import date
from typing import Any

from .models import StepDay


def _record_to_step_day(record: Any) -> StepDay:
    raw_date = record.date
    day = raw_date if isinstance(raw_date, date) else date.fromisoformat(str(raw_date))
    return StepDay(day=day, steps=int(record.steps))


def read_live_steps(start: date, end: date) -> list[StepDay]:
    from mifit import MiFit

    client = MiFit()
    records: list[StepDay] = []
    for _chunk, result in client.read_chunks(
        "steps", start.isoformat(), end.isoformat(), size="month"
    ):
        records.extend(_record_to_step_day(record) for record in result.records)
    return records

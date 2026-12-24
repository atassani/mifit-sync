from __future__ import annotations

import unittest
from datetime import date, timedelta

from mifit_steps_sync.models import SheetWeek, StepDay
from mifit_steps_sync.planner import plan_blank_week_updates
from mifit_steps_sync.weekly import (
    aggregate_weeks,
    latest_completed_sunday,
    parse_google_date,
    parse_sheet_rows,
)


class WeeklyTests(unittest.TestCase):
    def test_latest_completed_week_excludes_current_sunday(self) -> None:
        self.assertEqual(latest_completed_sunday(date(2026, 12, 20)), date(2026, 12, 13))
        self.assertEqual(latest_completed_sunday(date(2026, 12, 21)), date(2026, 12, 20))
        self.assertEqual(latest_completed_sunday(date(2026, 12, 24)), date(2026, 12, 20))

    def test_aggregate_monday_to_sunday(self) -> None:
        monday = date(2026, 9, 7)
        totals = aggregate_weeks(
            StepDay(day=monday + timedelta(days=offset), steps=1000 + offset) for offset in range(7)
        )
        self.assertEqual(totals[monday].steps, 7021)
        self.assertEqual(totals[monday].source_days, 7)

    def test_google_dates_and_sheet_rows(self) -> None:
        self.assertEqual(parse_google_date("07/09/2026"), date(2026, 9, 7))
        serial = (date(2026, 9, 7) - date(1899, 12, 30)).days
        self.assertEqual(parse_google_date(serial), date(2026, 9, 7))
        rows = parse_sheet_rows(
            [["Mes", "Semana", "Lunes", "Pasos"], ["septiembre", 37, serial, "45.678"]]
        )
        self.assertEqual(rows[0].stored_steps, 45678)
        self.assertEqual(rows[0].row, 2)

    def test_planner_only_fills_blank_complete_source_weeks(self) -> None:
        monday = date(2026, 9, 7)
        complete_days = [
            StepDay(day=monday + timedelta(days=offset), steps=1000) for offset in range(7)
        ]
        partial_monday = monday + timedelta(days=7)
        partial_days = [
            StepDay(day=partial_monday + timedelta(days=offset), steps=500) for offset in range(6)
        ]
        totals = aggregate_weeks(complete_days + partial_days)
        sheet = [
            SheetWeek(2, "septiembre", "37", monday, None),
            SheetWeek(3, "septiembre", "38", partial_monday, None),
            SheetWeek(4, "septiembre", "39", monday + timedelta(days=14), 999),
        ]
        updates, skipped = plan_blank_week_updates(
            sheet, totals, today=date(2026, 10, 1), require_seven_days=True
        )
        self.assertEqual([(item.row, item.steps) for item in updates], [(2, 7000)])
        self.assertEqual(len(skipped), 1)


if __name__ == "__main__":
    unittest.main()

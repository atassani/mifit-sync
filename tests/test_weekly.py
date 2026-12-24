from __future__ import annotations

import unittest
from datetime import date, timedelta

from mifit_steps_sync.models import SheetDay, StepDay
from mifit_steps_sync.planner import plan_blank_day_updates
from mifit_steps_sync.weekly import (
    index_step_days,
    latest_completed_day,
    parse_google_date,
    parse_sheet_rows,
)


class WeeklyTests(unittest.TestCase):
    def test_latest_completed_day_is_yesterday(self) -> None:
        self.assertEqual(latest_completed_day(date(2026, 12, 20)), date(2026, 12, 19))
        self.assertEqual(latest_completed_day(date(2026, 12, 24)), date(2026, 12, 23))
        self.assertEqual(latest_completed_day(date(2027, 1, 1)), date(2026, 12, 31))

    def test_index_preserves_daily_steps(self) -> None:
        monday = date(2026, 9, 7)
        steps = index_step_days(
            StepDay(day=monday + timedelta(days=offset), steps=1000 + offset) for offset in range(7)
        )
        self.assertEqual(steps[monday + timedelta(days=1)], 1001)

    def test_google_dates_and_sheet_rows(self) -> None:
        self.assertEqual(parse_google_date("07/09/2026"), date(2026, 9, 7))
        serial = (date(2026, 9, 7) - date(1899, 12, 30)).days
        self.assertEqual(parse_google_date(serial), date(2026, 9, 7))
        rows = parse_sheet_rows(
            [[serial, "45.678"], [serial + 1, 0], [serial + 2, ""]], first_row=3
        )
        self.assertEqual(rows[0].stored_steps, 45678)
        self.assertEqual(rows[0].row, 3)
        self.assertFalse(rows[1].can_fill)
        self.assertTrue(rows[2].can_fill)
        with self.assertRaises(ValueError):
            parse_sheet_rows([[serial, 100], [serial, 100]])

    def test_planner_fills_independently_completed_days(self) -> None:
        monday = date(2026, 9, 7)
        steps = index_step_days(
            StepDay(day=monday + timedelta(days=offset), steps=1000 + offset)
            for offset in (0, 1, 2, 5, 6, 7)
        )
        sheet = [
            SheetDay(2, monday, None),
            SheetDay(3, monday + timedelta(days=1), 0),
            SheetDay(4, monday + timedelta(days=2), None, has_formula=True),
            SheetDay(5, monday + timedelta(days=3), None),  # missing source day
            SheetDay(6, monday + timedelta(days=5), None),  # Saturday
            SheetDay(7, monday + timedelta(days=6), None),  # Sunday
            SheetDay(8, monday + timedelta(days=7), None),  # future Monday
        ]
        updates, skipped = plan_blank_day_updates(sheet, steps, today=date(2026, 9, 13))
        self.assertEqual([(item.row, item.steps) for item in updates], [(2, 1000), (6, 1005)])
        self.assertEqual(len(skipped), 1)
        updates, _ = plan_blank_day_updates(sheet, steps, today=date(2026, 9, 14))
        self.assertEqual(
            [(item.row, item.steps) for item in updates], [(2, 1000), (6, 1005), (7, 1006)]
        )


if __name__ == "__main__":
    unittest.main()

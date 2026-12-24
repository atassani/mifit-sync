from __future__ import annotations

import unittest
from datetime import date
from pathlib import Path

from mifit_steps_sync.config import Settings
from mifit_steps_sync.google_sheets import apply_updates, read_sheet_days, verify_updates
from mifit_steps_sync.models import PlannedUpdate


class FakeWorksheet:
    def __init__(self) -> None:
        self.payload = None
        self.ranges: list[str] = []
        self.values = [[46272, ""], [46273, ""]]
        self.formulas = [[], ['=IF(TRUE,"",1)']]

    def get(self, _range: str, **_kwargs: object) -> list[list[object]]:
        self.ranges.append(_range)
        if _range == "Q3:Q":
            return self.formulas
        return self.values

    def batch_update(self, payload: object, **_kwargs: object) -> None:
        self.payload = payload

    def batch_get(self, _ranges: object, **_kwargs: object) -> list[list[list[int]]]:
        self.ranges.extend(_ranges)
        return [[[7000]]]


class GoogleSheetsTests(unittest.TestCase):
    def test_reads_and_writes_configured_adjacent_column(self) -> None:
        worksheet = FakeWorksheet()
        settings = Settings(
            "example", "Example", Path("client"), Path("token"), Path("export"), 3, "P"
        )
        days = read_sheet_days(worksheet, settings)
        self.assertEqual(len(days), 2)
        self.assertEqual(days[0].row, 3)
        self.assertEqual(days[0].day, date(2026, 9, 7))
        self.assertTrue(days[0].can_fill)
        self.assertFalse(days[1].can_fill)
        self.assertEqual(worksheet.ranges, ["P3:Q", "Q3:Q"])

        update = PlannedUpdate(row=3, day=date(2026, 9, 7), steps=7000)
        apply_updates(worksheet, [update], settings.steps_column)
        self.assertEqual(worksheet.payload, [{"range": "Q3", "values": [[7000]]}])
        verify_updates(worksheet, [update], settings.steps_column)
        self.assertEqual(worksheet.ranges[-1], "Q3")

    def test_next_column_after_z(self) -> None:
        settings = Settings(
            "example", "Example", Path("client"), Path("token"), Path("export"), day_column="Z"
        )
        self.assertEqual(settings.steps_column, "AA")


if __name__ == "__main__":
    unittest.main()

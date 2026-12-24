from __future__ import annotations

import unittest
from datetime import date

from mifit_steps_sync.google_sheets import apply_updates, read_sheet_weeks, verify_updates
from mifit_steps_sync.models import PlannedUpdate


class FakeWorksheet:
    def __init__(self) -> None:
        self.payload = None
        self.values = [
            ["Mes", "Semana", "Lunes", "Pasos"],
            ["septiembre", 37, 46272, ""],
        ]

    def get(self, _range: str, **_kwargs: object) -> list[list[object]]:
        return self.values

    def batch_update(self, payload: object, **_kwargs: object) -> None:
        self.payload = payload

    def batch_get(self, _ranges: object, **_kwargs: object) -> list[list[list[int]]]:
        return [[[7000]]]


class GoogleSheetsTests(unittest.TestCase):
    def test_reads_rows_and_writes_only_column_d(self) -> None:
        worksheet = FakeWorksheet()
        weeks = read_sheet_weeks(worksheet)
        self.assertEqual(weeks[0].monday, date(2026, 9, 7))

        update = PlannedUpdate(
            row=2,
            monday=date(2026, 9, 7),
            sunday=date(2026, 9, 13),
            steps=7000,
            source_days=7,
        )
        apply_updates(worksheet, [update])
        self.assertEqual(worksheet.payload, [{"range": "D2", "values": [[7000]]}])
        verify_updates(worksheet, [update])


if __name__ == "__main__":
    unittest.main()

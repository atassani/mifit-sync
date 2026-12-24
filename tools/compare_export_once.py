"""One-off validator for the initial migration.

This command intentionally reads the exported JSON and has no Google Sheets write path.
Delete this file after the first reconciliation is accepted. The maintained weekly sync
command does not import it or depend on the export.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

from mifit_steps_sync.config import Settings
from mifit_steps_sync.google_sheets import open_worksheet, read_sheet_weeks
from mifit_steps_sync.weekly import (
    aggregate_weeks,
    latest_completed_sunday,
    load_step_days,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="One-off read-only comparison of exported Mi Fitness steps."
    )
    parser.add_argument("--steps-json", type=Path, help="override MIFIT_STEPS_EXPORT_PATH")
    parser.add_argument("--csv", type=Path, help="also write a CSV reconciliation report")
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    return parser


def _comparison_rows(settings: Settings, steps_json: Path, today: date) -> list[dict[str, object]]:
    totals = aggregate_weeks(load_step_days(steps_json))
    weeks = read_sheet_weeks(open_worksheet(settings))
    cutoff = latest_completed_sunday(today)
    rows: list[dict[str, object]] = []

    for week in weeks:
        sunday = week.monday + timedelta(days=6)
        if sunday > cutoff:
            continue
        total = totals.get(week.monday)
        if total is None:
            status = "no_source"
        elif total.source_days != 7:
            status = "incomplete_source"
        elif week.stored_steps is None:
            status = "sheet_blank"
        elif week.stored_steps == total.steps:
            status = "match"
        else:
            status = "mismatch"
        mifit_steps = total.steps if total else None
        rows.append(
            {
                "sheet_row": week.row,
                "month": week.month_label,
                "week_number": week.week_number,
                "monday": week.monday.isoformat(),
                "sunday": sunday.isoformat(),
                "sheet_steps": week.stored_steps,
                "mifit_steps": mifit_steps,
                "source_days": total.source_days if total else 0,
                "delta": (
                    mifit_steps - week.stored_steps
                    if mifit_steps is not None and week.stored_steps is not None
                    else None
                ),
                "status": status,
            }
        )
    return rows


def _print_rows(rows: list[dict[str, object]]) -> None:
    headers = ("row", "monday", "sheet", "mifit", "days", "delta", "status")
    print("  ".join(f"{header:>12}" for header in headers))
    for row in rows:
        values = (
            row["sheet_row"],
            row["monday"],
            row["sheet_steps"] if row["sheet_steps"] is not None else "-",
            row["mifit_steps"] if row["mifit_steps"] is not None else "-",
            row["source_days"],
            row["delta"] if row["delta"] is not None else "-",
            row["status"],
        )
        print("  ".join(f"{str(value):>12}" for value in values))


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        settings = Settings.from_env()
        rows = _comparison_rows(settings, args.steps_json or settings.steps_export_path, args.today)
        _print_rows(rows)
        if args.csv:
            _write_csv(args.csv, rows)
            print(f"Wrote {args.csv}")
    except (FileNotFoundError, OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    blocking = {"mismatch", "no_source", "incomplete_source"}
    return 2 if any(row["status"] in blocking for row in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())

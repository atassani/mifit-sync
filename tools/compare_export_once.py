"""One-off validator for the initial migration.

This command intentionally reads the exported JSON and has no Google Sheets write path.
Delete this file after the first reconciliation is accepted. The maintained weekly sync
command does not import it or depend on the export.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from mifit_steps_sync.config import Settings
from mifit_steps_sync.google_sheets import open_worksheet, read_sheet_days
from mifit_steps_sync.weekly import (
    index_step_days,
    latest_completed_day,
    load_step_days,
    week_monday,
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
    steps = index_step_days(load_step_days(steps_json))
    days = read_sheet_days(open_worksheet(settings), settings)
    cutoff = latest_completed_day(today)
    rows: list[dict[str, object]] = []

    for day in days:
        if day.day > cutoff:
            continue
        mifit_steps = steps.get(day.day)
        if mifit_steps is None:
            status = "no_source"
        elif day.stored_steps is None:
            status = "formula_blank" if day.has_formula else "sheet_blank"
        elif day.stored_steps == mifit_steps:
            status = "match"
        else:
            status = "mismatch"
        rows.append(
            {
                "sheet_row": day.row,
                "target_cell": f"{settings.steps_column}{day.row}",
                "date": day.day.isoformat(),
                "monday": week_monday(day.day).isoformat(),
                "sheet_steps": day.stored_steps,
                "mifit_steps": mifit_steps,
                "delta": (
                    mifit_steps - day.stored_steps
                    if mifit_steps is not None and day.stored_steps is not None
                    else None
                ),
                "status": status,
            }
        )
    return rows


def _print_rows(rows: list[dict[str, object]]) -> None:
    counts = Counter(str(row["status"]) for row in rows)
    print(f"Compared {len(rows)} completed daily rows.")
    for status, count in sorted(counts.items()):
        print(f"{status}: {count}")
    issues = [row for row in rows if row["status"] not in {"match", "sheet_blank"}]
    if not issues:
        return
    headers = ("cell", "date", "sheet", "mifit", "delta", "status")
    print("  ".join(f"{header:>12}" for header in headers))
    for row in issues:
        values = (
            row["target_cell"],
            row["date"],
            row["sheet_steps"] if row["sheet_steps"] is not None else "-",
            row["mifit_steps"] if row["mifit_steps"] is not None else "-",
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
    blocking = {"mismatch", "no_source", "formula_blank"}
    return 2 if any(row["status"] in blocking for row in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())

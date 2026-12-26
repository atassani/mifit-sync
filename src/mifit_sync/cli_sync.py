from __future__ import annotations

import argparse
import sys
from datetime import date

from .config import Settings
from .google_sheets import apply_updates, open_worksheet, read_sheet_days, verify_updates
from .mifit_source import read_live_steps
from .planner import plan_blank_day_updates
from .reporting import print_updates
from .weekly import index_step_days, latest_completed_day


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fill blank step counts for completed calendar days from live Mi Fitness data."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write planned updates; without this flag the command is a dry run",
    )
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        settings = Settings.from_env()
        worksheet = open_worksheet(settings)
        sheet_days = read_sheet_days(worksheet, settings)
        cutoff = latest_completed_day(args.today)
        candidates = [day for day in sheet_days if day.can_fill and day.day <= cutoff]
        if not candidates:
            print("No blank step counts for completed days to update.")
            return 0

        start = min(day.day for day in candidates)
        end = max(day.day for day in candidates)
        steps = index_step_days(read_live_steps(start, end))
        updates, skipped = plan_blank_day_updates(
            sheet_days,
            steps,
            today=args.today,
        )
        print_updates(updates, sys.stdout, settings.steps_column)
        for message in skipped:
            print(f"SKIP: {message}", file=sys.stderr)

        if not args.apply:
            print(f"Dry run: {len(updates)} update(s) planned; pass --apply to write them.")
            return 0

        # Re-read immediately before writing. A filled cell is never overwritten.
        fresh_by_row = {day.row: day for day in read_sheet_days(worksheet, settings)}
        safe_updates = [
            item
            for item in updates
            if item.row in fresh_by_row
            and fresh_by_row[item.row].day == item.day
            and fresh_by_row[item.row].can_fill
        ]
        if len(safe_updates) != len(updates):
            raise RuntimeError("the sheet changed after planning; no updates were written")

        apply_updates(worksheet, safe_updates, settings.steps_column)
        verify_updates(worksheet, safe_updates, settings.steps_column)
        print(f"Updated and verified {len(safe_updates)} daily step count(s).")
        return 0
    except (FileNotFoundError, OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

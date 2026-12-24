from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta

from .config import Settings
from .google_sheets import apply_updates, open_worksheet, read_sheet_weeks, verify_updates
from .mifit_source import read_live_steps
from .planner import plan_blank_week_updates
from .reporting import print_updates
from .weekly import aggregate_weeks, latest_completed_sunday


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fill blank complete weeks in Google Sheets from live Mi Fitness data."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write planned updates; without this flag the command is a dry run",
    )
    parser.add_argument(
        "--allow-partial-week",
        action="store_true",
        help="allow totals with fewer than seven daily Mi Fitness records",
    )
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        settings = Settings.from_env()
        worksheet = open_worksheet(settings)
        sheet_weeks = read_sheet_weeks(worksheet)
        cutoff = latest_completed_sunday(args.today)
        candidates = [
            week
            for week in sheet_weeks
            if week.stored_steps is None and week.monday + timedelta(days=6) <= cutoff
        ]
        if not candidates:
            print("No blank completed weeks to update.")
            return 0

        start = min(week.monday for week in candidates)
        end = max(week.monday + timedelta(days=6) for week in candidates)
        totals = aggregate_weeks(read_live_steps(start, end))
        updates, skipped = plan_blank_week_updates(
            sheet_weeks,
            totals,
            today=args.today,
            require_seven_days=not args.allow_partial_week,
        )
        print_updates(updates, sys.stdout)
        for message in skipped:
            print(f"SKIP: {message}", file=sys.stderr)

        if not args.apply:
            print(f"Dry run: {len(updates)} update(s) planned; pass --apply to write them.")
            return 0

        # Re-read immediately before writing. A filled cell is never overwritten.
        fresh_weeks = read_sheet_weeks(worksheet)
        fresh_by_row = {week.row: week for week in fresh_weeks}
        safe_updates = [
            item
            for item in updates
            if item.row in fresh_by_row
            and fresh_by_row[item.row].monday == item.monday
            and fresh_by_row[item.row].stored_steps is None
        ]
        if len(safe_updates) != len(updates):
            raise RuntimeError("the sheet changed after planning; no updates were written")

        apply_updates(worksheet, safe_updates)
        verify_updates(worksheet, safe_updates)
        print(f"Updated and verified {len(safe_updates)} week(s).")
        return 0
    except (FileNotFoundError, OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

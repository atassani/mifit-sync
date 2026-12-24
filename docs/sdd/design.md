# Design

## Data flow

```text
Mi Fitness export JSON ──> daily date matching ──> comparison report
                                                   ▲
Google Sheets date and steps columns ──────────────┘

Mi Fitness cloud ──> completed-day check ──> daily update plan ──> steps column
Google Sheets date and steps columns ─────────────▲              └─> read-back verification
```

## Components

- `weekly.py`: date parsing, daily matching, Monday grouping for reporting and day cutoff.
- `planner.py`: selects blank cells for completed calendar days and creates write plans.
- `mifit_source.py`: reads steps through the installed `mifit` client and its local session.
- `google_sheets.py`: OAuth, configured adjacent-column reads, batch writes, and read-back verification.
- `tools/compare_export_once.py`: disposable exported-data audit; no write path exists.
- `cli_sync.py`: live-data dry run and explicit `--apply` path.

The installed sync command does not import the temporary validator and does not read the
export path. Removing the one-off file after acceptance leaves the weekly command intact.

## Day boundary

The last eligible calendar date is yesterday in the computer's local calendar. A run
on Sunday captures through Saturday; a run on Monday can include Sunday's count.

## Identity and matching

The date in `GOOGLE_DAY_COLUMN` is the stable key for each individual daily record.
Duplicate dates in Mi Fitness or the sheet are errors.

Both commands start at `GOOGLE_FIRST_DATA_ROW` and preserve absolute sheet row numbers
for reporting and writing. The adjacent steps column is derived from `GOOGLE_DAY_COLUMN`,
including transitions such as Z to AA. Sheets date serials carry the full year, so dates
remain unambiguous across year boundaries.

## Completeness

Calendar completeness and source completeness are separate:

- Calendar complete: the date is before today.
- Source available: Mi Fitness returned a step record for that individual date.

The updater requires both conditions for each row. A missing source record leaves its
cell blank to be reconsidered on a future run. The value written is the individual step
count.

## Write safety

The updater has four guards:

1. Dry run by default.
2. Plan only blank step cells that do not contain a formula.
3. Re-read and compare row key plus blank state immediately before writing.
4. Read back every written cell and fail if it differs.

Writes are addressed exclusively to the steps column. Weekly summary formulas use the
daily values and remain outside the scope of the write operation.

## Authentication boundaries

- Xiaomi: `mifit` owns `~/.mifit/session.json`; this project never reads or prints the
  token directly.
- Google: OAuth uses only the Sheets scope. Client credentials and refresh tokens are
  local ignored files with the token set to mode 0600.
- Configuration: `.env` contains identifiers and paths only, never committed.

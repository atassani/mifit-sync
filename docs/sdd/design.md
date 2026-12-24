# Design

## Data flow

```text
Mi Fitness export JSON ──> weekly aggregation ──> comparison report
                                                   ▲
Google Sheets A:D ──────────────────────────────────┘

Mi Fitness cloud ──> weekly aggregation ──> safe update plan ──> Google Sheets D only
Google Sheets A:D ────────────────────────────▲               └─> read-back verification
```

## Components

- `weekly.py`: pure date parsing, Monday grouping, seven-day completeness, comparison.
- `planner.py`: selects blank, calendar-complete weeks and creates write plans.
- `mifit_source.py`: reads steps through the installed `mifit` client and its local session.
- `google_sheets.py`: OAuth, A:D reads, D-only batch writes, and read-back verification.
- `tools/compare_export_once.py`: disposable exported-data audit; no write path exists.
- `cli_sync.py`: live-data dry run and explicit `--apply` path.

The installed sync command does not import the temporary validator and does not read the
export path. Removing the one-off file after acceptance leaves the weekly command intact.

## Week boundary

Weeks are Monday 00:00 through Sunday 23:59 in the calendar dates returned by Mi Fitness.
The last eligible Sunday is always the day before the current week's Monday. Therefore a
Sunday execution updates only through the previous Sunday.

## Identity and matching

Column C's Monday date is the stable key. Month names are labels and week numbers can vary
at year boundaries, so neither is used for matching. Duplicate Mi Fitness dates are an
error rather than silently double-counted.

## Completeness

Calendar completeness and source completeness are separate:

- Calendar complete: the week's Sunday is before the current Monday.
- Source complete: Mi Fitness returned one record for each of the seven dates.

The updater requires both by default. `--allow-partial-week` is an explicit operator
override because summing six days can silently understate a week.

## Write safety

The updater has four guards:

1. Dry run by default.
2. Plan only blank D cells.
3. Re-read and compare row key plus blank state immediately before writing.
4. Read back every written cell and fail if it differs.

No code path writes columns A–C or overwrites an existing D value.

## Authentication boundaries

- Xiaomi: `mifit` owns `~/.mifit/session.json`; this project never reads or prints the
  token directly.
- Google: OAuth uses only the Sheets scope. Client credentials and refresh tokens are
  local ignored files with the token set to mode 0600.
- Configuration: `.env` contains identifiers and paths only, never committed.

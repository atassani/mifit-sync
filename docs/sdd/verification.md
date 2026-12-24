# Verification record

## Automated checks

- Day boundary test confirms that every run excludes the current day, including Sunday
  runs and year changes.
- The planner test verifies individual daily step values, including zero, and excludes
  blank formula cells from updates.
- Sheet parsing test covers a Google serial date, Spanish-style `DD/MM/YYYY`, and a
  formatted thousands value. The column-address test checks the first data row,
  configurable column P, derived column Q, and the transition Z to AA.
- Planner test confirms that missing individual source days are skipped, other completed
  days can be planned independently, and nonblank rows are preserved.
- Ruff lint and formatting checks pass.

Run the repeatable checks with:

```bash
pytest
ruff check .
ruff format --check .
```

## Export checks

The 2026 steps export originally contained one record for each date from January 1 through
December 24: 358 records. The comparison export is extended to start December 29, 2025,
matching the first daily rows of the sheet.

The calendar cutoff on December 24, 2026 is December 23. Today's step count is excluded
from both comparison and sync.

## Real integration checks

Google OAuth authorization and the rebuilt read-only comparison succeeded. The configured
sheet contains serial dates and individual daily counts. Blank eligible rows have matching
records for their dates. The private reconciliation is saved in the ignored `reports/`
directory.

The update planner was checked against the reconciliation using the same exported records.
It selected exactly the ordinary blank cells reported by the comparison. The downstream
weekly summary formulas were also checked and follow the adjacent daily counts through
the sheet's weekly average formulas.

A live dry run using the daily cutoff produced exactly the same eligible blank dates and
daily counts as the exported-data comparison.

## Annual spreadsheet restructuring

The year blocks were reordered using native column moves. Historical data, calculated
weekly summary values, formula presence, sampled cell formats, and column widths were
verified before and after the migration. The next annual block starts with the first
Monday of its year and its summary includes weekly start/end dates and month groups.
The new weekly and monthly formulas return blank until daily data is available. Existing
conditional-format rules were checked and adjusted for shifted column references. The
sync's configured day column follows the selected annual data block.

Remaining checks:

1. Review every discrepancy in the manually populated period.
2. Review the live dry run plan.
3. Then run `mifit-steps-sync --apply` and verify the saved cells.

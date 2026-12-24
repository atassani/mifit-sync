# Verification record

## Automated checks

- Week boundary test confirms a Sunday run excludes the current week.
- Aggregation test confirms Monday-to-Sunday grouping and totals.
- Sheet parsing test covers a Google serial date, Spanish-style `DD/MM/YYYY`, and a
  formatted thousands value.
- Planner test confirms blank complete weeks are planned, partial source weeks are
  skipped, and nonblank rows are preserved.
- Ruff lint and formatting checks pass.

Run the repeatable checks with:

```bash
pytest
ruff check .
ruff format --check .
```

## Export checks

The 2026 steps export originally contained one record for each date from January 1 through
December 24: 358 records. For weekly validation, the comparison export is extended to
start Monday, December 29, 2025, so the first cross-year week can contain seven days.

The current calendar cutoff on December 24, 2026 is Sunday, December 20. The week starting
December 21 is intentionally excluded from comparison and sync.

## Real integration checks still required

These checks wait for the local Google OAuth client file:

1. Authorize the read-only one-off comparison against the real worksheet.
2. Confirm dates in column C are returned as expected and map to Monday rows.
3. Review every mismatch for the manually populated period through September.
4. Confirm later rows appear as `sheet_blank` with seven source days.
5. Run `mifit-steps-sync` without `--apply` and reconcile its proposed values to the
   accepted one-off comparison.
6. Only then run the first `mifit-steps-sync --apply` and verify the saved cells.

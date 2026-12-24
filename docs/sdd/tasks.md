# Delivery tasks

## Phase 1 — Export and specification

- [x] Install and verify `mifit`.
- [x] Complete Xiaomi QR login through the Xiaomi Account scanner.
- [x] Export 2026 daily steps.
- [x] Define sheet contract and day-boundary rules.
- [x] Define privacy boundaries and ignored files.

## Phase 2 — Read-only comparison

- [x] Parse exported Mi Fitness JSON.
- [x] Match daily records by date and exclude today and future dates.
- [x] Parse Sheets dates with configurable start row and day column.
- [x] Report match, mismatch, blank, missing, and blank formula statuses.
- [x] Add optional CSV report.
- [x] Complete first Google OAuth authorization locally.
- [x] Run comparison against the configured private worksheet.
- [ ] Review all pre-September mismatches before any write.
- [ ] Delete `tools/compare_export_once.py` after the reconciliation is accepted.
- [ ] Remove the export-path setting after deleting the temporary validator.

## Phase 3 — Safe updater

- [x] Read live Mi Fitness data for blank completed days.
- [x] Exclude the current day, including Sunday runs.
- [x] Require a source record for each date and skip it if absent.
- [x] Make dry run the default.
- [x] Re-read before writing and reject races.
- [x] Write only the adjacent step column and verify read-back.
- [x] Run a real dry run and reconcile its plan against the comparison.
- [ ] Review the dry run plan before applying.
- [ ] Run the first `--apply` only after the comparison is accepted.

## Phase 4 — Operational improvements

- [ ] Decide whether to schedule weekly execution after the first successful manual run.
- [ ] Add structured logs if scheduled execution is adopted.
- [ ] Add notifications for skipped or mismatched weeks if useful.
- [ ] Consider a GitHub remote only after `git status --ignored` confirms secrets and
  health exports are excluded.

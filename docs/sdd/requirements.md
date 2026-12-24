# Requirements

## Goal

Keep individual daily steps in the private Google Sheets tab configured by
`GOOGLE_WORKSHEET_NAME` aligned with Mi Fitness while preserving manually recorded data.
The spreadsheet's weekly summary derives its values from these daily records.

## Sheet contract

- `GOOGLE_DAY_COLUMN` identifies the column containing individual calendar dates.
- The column immediately to its right holds daily integer step counts and is writable.
- `GOOGLE_FIRST_DATA_ROW` identifies the first daily data row (default: 2).
  Rows before it may contain headings or summaries and are excluded.
- Date cells must contain a complete date, either a Sheets date or a supported text date.

## Functional requirements

### R1 — Temporary read-only comparison

- Read daily steps from a previously exported Mi Fitness JSON file.
- Include the prior Monday when the first 2026 week crosses the year boundary.
- Read the configured date column and adjacent steps column through Google Sheets API.
- Match each completed calendar date to its exported daily step count.
- Report matches, mismatches, blank targets, missing source, and blank formulas.
- Do not write to Google Sheets.
- Keep this as a disposable one-off tool, not an installed long-term command.
- Remove it after the first reconciliation is reviewed and accepted.

### R2 — Safe updater

- Read step data live from the Mi Fitness cloud using the local `mifit` session.
- Consider only daily rows dated on or before yesterday in the computer's local calendar.
- Evaluate each day independently of its week.
- Consider only rows with blank step cells and no formula.
- Require a Mi Fitness record for the individual date being written.
- Preview changes unless the operator passes `--apply`.
- Re-read the sheet immediately before writing.
- Abort without writing if a planned row changed.
- Write only the column immediately to the right of `GOOGLE_DAY_COLUMN` and verify the saved values.
- Never overwrite a nonblank cell.

### R3 — Privacy and credentials

- Spreadsheet identifiers live in `.env`, which Git ignores.
- Google OAuth client files and tokens live in `secrets/`, which Git ignores.
- Xiaomi session tokens remain in `~/.mifit/`, outside the repository.
- Health exports, the temporary comparison tool's inputs, and reports are not committed.
- Documentation and examples contain placeholders, not personal identifiers or health data.

## Acceptance criteria

1. A Sunday run can update through Saturday, and all runs exclude the current day.
2. A blank historical daily step cell with an available source record is proposed for update.
3. An existing step value or formula is never proposed or changed.
4. A missing daily source record is skipped; other completed days can still be updated.
5. The temporary comparison identifies equal and unequal daily counts without writing.
6. An apply run verifies the values read back from Google Sheets.
7. Automated tests cover day boundaries, missing source records, date parsing, column addressing, and
   update planning.

## Non-goals for version 0.1

- Changing the configured date column, formatting, formulas, or worksheet structure.
- Creating a missing date row that does not already exist in the sheet.
- Publishing the repository or creating cloud credentials.

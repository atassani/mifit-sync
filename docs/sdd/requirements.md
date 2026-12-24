# Requirements

## Goal

Keep weekly step totals in the private Google Sheets tab configured by
`GOOGLE_WORKSHEET_NAME` aligned with Mi Fitness while preserving manually recorded data.

## Sheet contract

- Column A: Spanish month label; preserved, not used as a key.
- Column B: displayed week number; preserved, not used as a key.
- Column C: starting Monday; authoritative key for a week.
- Column D: weekly step total; the only writable column.
- Row 1 is a header row.

## Functional requirements

### R1 — Temporary read-only comparison

- Read daily steps from a previously exported Mi Fitness JSON file.
- Include the prior Monday when the first 2026 week crosses the year boundary.
- Read A:D from the configured worksheet through Google Sheets API.
- Aggregate steps from Monday through Sunday.
- Compare complete source weeks with stored column-D totals.
- Report matches, mismatches, blank targets, missing source, and incomplete source.
- Do not write to Google Sheets.
- Keep this as a disposable one-off tool, not an installed long-term command.
- Remove it after the first reconciliation is reviewed and accepted.

### R2 — Safe updater

- Read step data live from the Mi Fitness cloud using the local `mifit` session.
- Consider only rows whose Sunday is before the current week's Monday.
- Exclude the current week even when run on Sunday.
- Consider only rows where column D is blank.
- Require seven daily source records by default.
- Preview changes unless the operator passes `--apply`.
- Re-read the sheet immediately before writing.
- Abort without writing if a planned row changed.
- Write only column D and verify the saved values.
- Never overwrite a nonblank cell.

### R3 — Privacy and credentials

- Spreadsheet identifiers live in `.env`, which Git ignores.
- Google OAuth client files and tokens live in `secrets/`, which Git ignores.
- Xiaomi session tokens remain in `~/.mifit/`, outside the repository.
- Health exports, the temporary comparison tool's inputs, and reports are not committed.
- Documentation and examples contain placeholders, not personal identifiers or health data.

## Acceptance criteria

1. A Sunday run excludes that same Monday-to-Sunday week.
2. A blank historical D cell with seven source days is proposed for update.
3. A nonblank D cell is never proposed or changed.
4. A week with fewer than seven source records is skipped by default.
5. The temporary comparison identifies equal and unequal totals without writing.
6. An apply run verifies the values read back from Google Sheets.
7. Automated tests cover week boundaries, aggregation, date parsing, comparison, and
   update planning.

## Non-goals for version 0.1

- Changing columns A–C, formatting, formulas, or worksheet structure.
- Backfilling a missing week row that does not already exist in the sheet.
- Automatically accepting partial Mi Fitness weeks.
- Publishing the repository or creating cloud credentials.

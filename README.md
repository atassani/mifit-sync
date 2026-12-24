# Mi Fitness weekly steps sync

This project reconciles daily Mi Fitness step data with the weekly totals in a private
Google Sheet, then fills only blank, fully completed Monday-to-Sunday weeks.

The workflow is deliberately split into two commands with different lifecycles:

1. `tools/compare_export_once.py` is a temporary, read-only migration validator. It reads
   the exported Mi Fitness JSON and the existing values in column D. Delete it after the
   initial process is accepted.
2. `mifit-steps-sync` is the maintained weekly command. It reads Mi Fitness live and plans
   updates. It is a dry run unless
   `--apply` is passed, never overwrites a nonblank cell, and verifies every write.

See [the requirements](docs/sdd/requirements.md), [design](docs/sdd/design.md), and
[task plan](docs/sdd/tasks.md) for the specification-driven development record.

## Install

Python 3.12 or later is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
```

Fill the private values in `.env`. The actual `.env`, OAuth files, Mi Fitness exports,
and reports are ignored by Git.

## Connect Xiaomi / Mi Fitness

1. Install Mi Fitness on the phone and confirm that the device data has synced to the
   Xiaomi cloud.
2. Run `mifit login` in the activated virtual environment.
3. On a Xiaomi/Redmi phone, scan the displayed code from **Settings → Xiaomi Account →
   scanner icon**. Do not use Mi Fitness's device-pairing scanner; it reports that this
   account-login code is unsupported.
4. Confirm the login on the phone.

The session is stored in `~/.mifit/session.json`, outside this repository. It includes an
account-level Xiaomi token, so treat it like a password and never copy it into the repo.

To create the JSON used by the comparison command:

```bash
mkdir -p exports/2026
mifit export steps --from 2025-12-29 --to 2026-12-31 \
  --long --json exports/2026/steps.json
```

The three December 2025 dates make the Monday-to-Sunday week crossing into 2026 complete;
the one-off comparison still uses only week rows present in the sheet.

## Connect Google Sheets

The programs use OAuth with the narrow `spreadsheets` scope.

1. Create or select a project in Google Cloud Console.
2. Enable **Google Sheets API**.
3. Configure the OAuth consent screen. If the app is in testing, add your Google account
   as a test user.
4. Create an OAuth client of type **Desktop app**.
5. Download its JSON file to `secrets/google-oauth-client.json`.
6. Put the spreadsheet ID and worksheet name in `.env`. The ID is the value between `/d/`
   and `/edit` in the Google Sheets URL.

On the first command run, a browser opens for Google authorization. The refresh token is
saved to `secrets/google-oauth-token.json` with owner-only permissions. Both files are
ignored by Git.

## Compare before writing

```bash
python tools/compare_export_once.py \
  --csv reports/steps-comparison-2026.csv
```

The report uses the Monday in column C as the stable key. It reports `match`, `mismatch`,
`sheet_blank`, `no_source`, or `incomplete_source`. A mismatch or incomplete/missing
source exits with status 2; blanks alone are expected and do not fail the command.

After the reconciliation is accepted, remove `tools/compare_export_once.py` and the
`MIFIT_STEPS_EXPORT_PATH` line from `.env`; the weekly sync command uses neither.

## Preview and apply missing weeks

Preview only:

```bash
mifit-steps-sync
```

Write and verify the planned cells:

```bash
mifit-steps-sync --apply
```

The current Monday-to-Sunday week is excluded, including when the command runs on Sunday.
By default a weekly total needs all seven daily Mi Fitness records. Use
`--allow-partial-week` only after manually reviewing why source days are absent.

## Tests

```bash
python -m unittest discover -s tests -v
ruff check .
```

## Privacy and Git

Before committing, `git status --short --ignored` should show `.env`, `secrets/`,
`exports/`, and `reports/` as ignored. Never add `~/.mifit/session.json`, OAuth client
secrets, OAuth tokens, exported health data, or the private spreadsheet ID to Git.

# Mi Fitness weekly steps sync

This project reconciles daily Mi Fitness step data with daily counts in a private
Google Sheet, then fills blank cells for completed calendar days.
Weekly summary formulas can use those daily counts.

The workflow is deliberately split into two commands with different lifecycles:

1. `tools/compare_export_once.py` is a temporary, read-only migration validator. It reads
   the exported Mi Fitness JSON and the existing daily values in the configured steps column. Delete it after the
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

The three December 2025 dates cover the corresponding daily rows at the start of the sheet.
The one-off comparison uses only dated rows present in the sheet.

## Connect Google Sheets

OAuth allows the Python program to access Google Sheets with your permission. The consent
screen is the Google page where you authorize that access. The program requests the
`spreadsheets` scope for reading and updating spreadsheets accessible to your account.

### 1. Create personal OAuth credentials (recommended)

For a script used by one person, Google's Personal mode combines project setup and
client creation. Sign into Google Cloud Console with the account you use for your sheet.

1. Open [Personal mode setup](https://console.cloud.google.com/auth/overview/personal).
2. Select an existing Personal mode project or create a new one. Use the name
   `mifit-steps-sync` if Google lets you name it.
3. In **Application type**, choose **Desktop app**.
4. Review the terms, check the agreement box if you agree, and click **Continue**.
5. In the confirmation window, click **Download JSON**. Save the file before closing
   the window, as Google may only display the full client secret during creation.

Personal mode authorizes only the account that created the project and avoids the
seven-day refresh-token expiry used by External apps in Testing. Personal mode is a
permanent setting for that Cloud project. If you later distribute the software, each
user can create their own credentials, or you can create another Cloud project.

See Google's [Personal mode guide](https://support.google.com/cloud/answer/15544987).

### 2. Enable the Google Sheets API

1. In Cloud Console, use the project selector at the top to select the project from
   step 1 (the default project name may be `personal-mode-app`).
2. Open the [Google Sheets API page](https://console.cloud.google.com/apis/library/sheets.googleapis.com).
3. Check that the selected project is still the correct one.
4. Click **Enable**. If the page shows **Manage**, the API is already enabled.

### 3. Save the local credentials

Create the `secrets` directory in this repository if it does not exist:

```bash
mkdir -p secrets
```

Move the JSON file from your Downloads folder into `secrets/` and rename it
`google-oauth-client.json`. In Finder, use **Go → Go to Folder** (Command+Shift+G) to
open the project's `secrets` directory.

The resulting relative path must be `secrets/google-oauth-client.json`.
The `secrets/` directory is ignored by Git.

### 4. Configure the spreadsheet

In the ignored `.env` file, set `GOOGLE_SPREADSHEET_ID` to the part of your sheet's URL
between `/d/` and `/edit`, and `GOOGLE_WORKSHEET_NAME` to the exact tab name.
Set `GOOGLE_FIRST_DATA_ROW` to the row number containing the first daily date. The default
is 2. Set `GOOGLE_DAY_COLUMN` to the letter of the column containing individual dates.
For example, `P` selects column P for dates and automatically selects column Q for daily
step counts. Both commands skip headings or summaries above the configured row.
The same configuration determines the read range, update addresses, and verification.
When a new annual block is inserted to the left of the current data, update
`GOOGLE_DAY_COLUMN` to the new location of the desired annual date column. Complete any
remaining dates in the previous annual block before switching to the new one.
Keep the two OAuth file paths from `.env.example`.

### 5. Authorize the program for the first time

From the project directory, activate the virtual environment and run the read-only
comparison command below. A Google sign-in page opens in your browser. Select the same
account that created the Personal mode project, review the requested Sheets access and
grant permission. When Google confirms success, return to the terminal.

The program creates `secrets/google-oauth-token.json` automatically and uses that token
for subsequent runs. Keep both credential files private.

### Alternative setup using an existing External project

If you have already configured a Cloud project for External OAuth, you can use it with
these steps as an alternative to Personal mode:

1. Select the project and enable the Sheets API using the steps above.
2. Open [Google Auth Platform → Branding](https://console.cloud.google.com/auth/branding).
3. If prompted to set up Google Auth Platform, choose **Get started**, enter an app name
   such as `Mi Fitness Steps Sync`, select your email for support, and proceed.
4. Choose **External** for a personal Google account; **Internal** is available for
   eligible Google Workspace organization projects. Enter your contact email and finish
   the setup after reviewing the data policy.
5. On [Audience](https://console.cloud.google.com/auth/audience), if the app is in
   Testing, add the Google account that has access to the spreadsheet under Test users.
6. On [Data Access](https://console.cloud.google.com/auth/scopes), add the scope
   `https://www.googleapis.com/auth/spreadsheets` and save.
7. Open [Clients](https://console.cloud.google.com/auth/clients), click **Create client**,
   choose **Desktop app**, enter a name, and click **Create**.
8. Download the JSON file and follow steps 3–5 above.

An External app in Testing has a seven-day refresh-token lifetime. For a weekly personal
sync, use a Personal mode project where available. See the [Sheets Python quickstart](https://developers.google.com/workspace/sheets/api/quickstart/python)
and [Google's token lifetime documentation](https://developers.google.com/identity/protocols/oauth2).

## Compare before writing

```bash
python tools/compare_export_once.py \
  --csv reports/steps-daily-comparison-2026.csv
```

The report uses each individual calendar date as the stable key and compares its daily
step count against the export. It reports `match`, `mismatch`, `sheet_blank`, `no_source`,
or `formula_blank`. A mismatch, missing source, or blank
formula exits with status 2. Ordinary blank cells are expected. The CSV contains each
eligible day's target cell, date, week starting Monday, values, difference and status.

After the reconciliation is accepted, remove `tools/compare_export_once.py` and the
`MIFIT_STEPS_EXPORT_PATH` line from `.env`; the weekly sync command uses neither.

## Preview and apply missing days

Preview only:

```bash
mifit-steps-sync
```

Write and verify the planned cells:

```bash
mifit-steps-sync --apply
```

The last eligible date is yesterday in the computer's local calendar. Each day is
evaluated independently. A missing Xiaomi record leaves that day's cell blank for a
future run. Existing values, including zero, and formulas are preserved.

## Tests

```bash
python -m unittest discover -s tests -v
ruff check .
```

## Privacy and Git

Before committing, `git status --short --ignored` should show `.env`, `secrets/`,
`exports/`, and `reports/` as ignored. Never add `~/.mifit/session.json`, OAuth client
secrets, OAuth tokens, exported health data, or the private spreadsheet ID to Git.

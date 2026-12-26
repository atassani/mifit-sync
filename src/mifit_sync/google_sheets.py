from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from .config import Settings
from .models import PlannedUpdate, SheetDay
from .weekly import parse_optional_steps, parse_sheet_rows

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def _write_token(path: Path, token_json: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token_json, encoding="utf-8")
    os.chmod(path, 0o600)


def authorize(settings: Settings) -> Any:
    import gspread
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    credentials = None
    if settings.oauth_token_file.exists():
        credentials = Credentials.from_authorized_user_file(str(settings.oauth_token_file), SCOPES)
    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        _write_token(settings.oauth_token_file, credentials.to_json())
    if not credentials or not credentials.valid:
        if not settings.oauth_client_file.exists():
            raise FileNotFoundError(
                f"Google OAuth client file not found: {settings.oauth_client_file}"
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(settings.oauth_client_file), SCOPES)
        credentials = flow.run_local_server(port=0)
        _write_token(settings.oauth_token_file, credentials.to_json())
    return gspread.authorize(credentials)


def open_worksheet(settings: Settings) -> Any:
    client = authorize(settings)
    spreadsheet = client.open_by_key(settings.spreadsheet_id)
    return spreadsheet.worksheet(settings.worksheet_name)


def read_sheet_days(worksheet: Any, settings: Settings) -> list[SheetDay]:
    from gspread.utils import DateTimeOption, ValueRenderOption

    values = worksheet.get(
        f"{settings.day_column}{settings.first_data_row}:{settings.steps_column}",
        value_render_option=ValueRenderOption.unformatted,
        date_time_render_option=DateTimeOption.serial_number,
    )
    days = parse_sheet_rows(values, first_row=settings.first_data_row)
    formulas = worksheet.get(
        f"{settings.steps_column}{settings.first_data_row}:{settings.steps_column}",
        value_render_option=ValueRenderOption.formula,
    )
    formula_rows = {
        row
        for row, values in enumerate(formulas, start=settings.first_data_row)
        if values and str(values[0]).startswith("=")
    }
    return [replace(day, has_formula=day.row in formula_rows) for day in days]


def apply_updates(worksheet: Any, updates: Sequence[PlannedUpdate], steps_column: str) -> None:
    if not updates:
        return
    payload = [{"range": f"{steps_column}{item.row}", "values": [[item.steps]]} for item in updates]
    worksheet.batch_update(payload, raw=True)


def verify_updates(worksheet: Any, updates: Sequence[PlannedUpdate], steps_column: str) -> None:
    from gspread.utils import ValueRenderOption

    if not updates:
        return
    ranges = [f"{steps_column}{item.row}" for item in updates]
    results = worksheet.batch_get(ranges, value_render_option=ValueRenderOption.unformatted)
    failures: list[str] = []
    for item, result in zip(updates, results, strict=True):
        actual = result[0][0] if result and result[0] else None
        if parse_optional_steps(actual) != item.steps:
            failures.append(f"{steps_column}{item.row}: expected {item.steps}, got {actual!r}")
    if failures:
        raise RuntimeError("Google Sheets verification failed: " + "; ".join(failures))

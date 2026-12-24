from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    spreadsheet_id: str
    worksheet_name: str
    oauth_client_file: Path
    oauth_token_file: Path
    steps_export_path: Path
    first_data_row: int = 2
    day_column: str = "A"

    @property
    def steps_column(self) -> str:
        from gspread.utils import a1_to_rowcol, rowcol_to_a1

        _, column = a1_to_rowcol(f"{self.day_column}1")
        return rowcol_to_a1(1, column + 1)[:-1]

    @classmethod
    def from_env(cls, env_file: Path | None = None) -> Settings:
        load_dotenv(dotenv_path=env_file)
        spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID", "").strip()
        if not spreadsheet_id:
            raise ValueError("GOOGLE_SPREADSHEET_ID is missing; copy .env.example to .env")
        worksheet_name = os.getenv("GOOGLE_WORKSHEET_NAME", "").strip()
        if not worksheet_name:
            raise ValueError("GOOGLE_WORKSHEET_NAME is missing; copy .env.example to .env")
        try:
            first_data_row = int(os.getenv("GOOGLE_FIRST_DATA_ROW", "2"))
        except ValueError as exc:
            raise ValueError("GOOGLE_FIRST_DATA_ROW must be a positive row number") from exc
        if first_data_row < 1:
            raise ValueError("GOOGLE_FIRST_DATA_ROW must be a positive row number")
        day_column = os.getenv("GOOGLE_DAY_COLUMN", "").strip().upper()
        if not re.fullmatch(r"[A-Z]{1,3}", day_column):
            raise ValueError("GOOGLE_DAY_COLUMN must be a column letter, such as P or AA")

        return cls(
            spreadsheet_id=spreadsheet_id,
            worksheet_name=worksheet_name,
            oauth_client_file=Path(
                os.getenv("GOOGLE_OAUTH_CLIENT_FILE", "secrets/google-oauth-client.json")
            ).expanduser(),
            oauth_token_file=Path(
                os.getenv("GOOGLE_OAUTH_TOKEN_FILE", "secrets/google-oauth-token.json")
            ).expanduser(),
            steps_export_path=Path(
                os.getenv("MIFIT_STEPS_EXPORT_PATH", "exports/2026/steps.json")
            ).expanduser(),
            first_data_row=first_data_row,
            day_column=day_column,
        )

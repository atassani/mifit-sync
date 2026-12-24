from __future__ import annotations

import os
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

    @classmethod
    def from_env(cls, env_file: Path | None = None) -> Settings:
        load_dotenv(dotenv_path=env_file)
        spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID", "").strip()
        if not spreadsheet_id:
            raise ValueError("GOOGLE_SPREADSHEET_ID is missing; copy .env.example to .env")
        worksheet_name = os.getenv("GOOGLE_WORKSHEET_NAME", "").strip()
        if not worksheet_name:
            raise ValueError("GOOGLE_WORKSHEET_NAME is missing; copy .env.example to .env")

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
        )

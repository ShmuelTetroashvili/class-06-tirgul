"""Google OAuth credential loading from GOOGLE_PRIVATE_DIR (no browser auth)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

ENV_PRIVATE_DIR = "GOOGLE_PRIVATE_DIR"


def get_private_dir() -> Path:
    """Return the validated private credentials directory from the environment."""
    raw_path = os.environ.get(ENV_PRIVATE_DIR, "").strip()
    if not raw_path:
        raise RuntimeError(
            f"Environment variable {ENV_PRIVATE_DIR} is not set."
        )
    private_dir = Path(raw_path)
    if not private_dir.is_dir():
        raise RuntimeError(
            f"{ENV_PRIVATE_DIR} does not point to an existing directory."
        )
    return private_dir


def resolve_auth_files(private_dir: Path) -> tuple[Path, Path]:
    """Verify client_secret*.json and token.json exist in the private folder."""
    client_files = sorted(private_dir.glob("client_secret*.json"))
    if not client_files:
        raise FileNotFoundError(
            f"No client_secret*.json file found in {ENV_PRIVATE_DIR}."
        )
    token_path = private_dir / "token.json"
    if not token_path.is_file():
        raise FileNotFoundError(
            f"token.json not found in {ENV_PRIVATE_DIR}."
        )
    return client_files[0], token_path


def load_credentials() -> Credentials:
    """Load existing OAuth credentials and silently refresh them if expired."""
    private_dir = get_private_dir()
    _, token_path = resolve_auth_files(private_dir)
    creds = Credentials.from_authorized_user_file(str(token_path))

    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            token_path.write_text(creds.to_json(), encoding="utf-8")
        else:
            raise RuntimeError(
                "Google OAuth token is invalid and cannot be refreshed "
                "automatically. Re-authenticate outside the MCP server."
            )
    return creds


def get_gmail_service() -> Any:
    """Build an authenticated Gmail API v1 client."""
    return build(
        "gmail", "v1", credentials=load_credentials(), cache_discovery=False
    )


def get_calendar_service() -> Any:
    """Build an authenticated Google Calendar API v3 client."""
    return build(
        "calendar", "v3", credentials=load_credentials(), cache_discovery=False
    )

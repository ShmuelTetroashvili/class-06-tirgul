"""Helper utilities for parsing Gmail headers, bodies, and API errors."""

from __future__ import annotations

import base64
import html
import re
from typing import Any

from googleapiclient.errors import HttpError

MAX_BODY_CHARS = 20_000


def format_http_error(err: HttpError, action: str) -> RuntimeError:
    """Return a safe, user-friendly error message for Gmail API failures."""
    status = getattr(err.resp, "status", "unknown")
    detail = str(err).lower()
    if status == 403 and ("insufficient" in detail or "scope" in detail):
        return RuntimeError(
            f"Gmail API permission denied (403) while {action}. "
            "Ensure token.json includes the required Gmail scope "
            "(such as gmail.readonly for reading/searching or gmail.compose for drafts)."
        )
    return RuntimeError(f"Gmail API error ({status}) while {action}.")


def get_header(headers: list[dict[str, str]], name: str) -> str:
    """Look up an email header case-insensitively."""
    target = name.lower()
    for item in headers:
        if item.get("name", "").lower() == target:
            return item.get("value", "")
    return ""


def _decode_data(data: str) -> str:
    """Decode base64url-encoded Gmail payload data to UTF-8 text."""
    padded = data + "=" * (-len(data) % 4)
    raw = base64.urlsafe_b64decode(padded.encode("ascii"))
    return raw.decode("utf-8", errors="replace")


def _strip_html(raw_html: str) -> str:
    """Convert basic HTML email content into readable plain text."""
    cleaned = re.sub(
        r"<(script|style)[^>]*>.*?</\1>", "", raw_html, flags=re.I | re.S
    )
    cleaned = re.sub(r"<br\s*/?>", "\n", cleaned, flags=re.I)
    cleaned = re.sub(r"</p>", "\n\n", cleaned, flags=re.I)
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    return html.unescape(cleaned).strip()


def extract_body(payload: dict[str, Any]) -> str:
    """Extract plain text (falling back to stripped HTML) from a MIME payload."""
    plain_parts: list[str] = []
    html_parts: list[str] = []

    def walk(part: dict[str, Any]) -> None:
        mime = part.get("mimeType", "")
        data = part.get("body", {}).get("data")
        if data:
            if mime == "text/plain":
                plain_parts.append(_decode_data(data))
            elif mime == "text/html":
                html_parts.append(_strip_html(_decode_data(data)))
        for child in part.get("parts", []):
            walk(child)

    walk(payload)
    text = "\n".join(plain_parts).strip() or "\n".join(html_parts).strip()
    if len(text) > MAX_BODY_CHARS:
        return text[:MAX_BODY_CHARS] + "\n...[truncated]"
    return text

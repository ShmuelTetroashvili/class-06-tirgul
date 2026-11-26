"""Gmail tool implementations: search, read, and draft creation only."""

from __future__ import annotations

import base64
from email.message import EmailMessage
from typing import Any

from googleapiclient.errors import HttpError

from gmail_helpers import extract_body, format_http_error, get_header
from google_auth import get_gmail_service

_METADATA_HEADERS = ["From", "To", "Subject", "Date"]


def search_emails(query: str, max_results: int = 10) -> dict[str, Any]:
    """Search Gmail messages matching a query and return message summaries."""
    limit = max(1, min(int(max_results), 50))
    service = get_gmail_service()
    try:
        listing = (
            service.users()
            .messages()
            .list(userId="me", q=query, maxResults=limit)
            .execute()
        )
        messages: list[dict[str, str]] = []
        for item in listing.get("messages", []):
            msg = (
                service.users()
                .messages()
                .get(
                    userId="me",
                    id=item["id"],
                    format="metadata",
                    metadataHeaders=_METADATA_HEADERS,
                )
                .execute()
            )
            headers = msg.get("payload", {}).get("headers", [])
            messages.append(
                {
                    "message_id": msg.get("id", ""),
                    "thread_id": msg.get("threadId", ""),
                    "from": get_header(headers, "From"),
                    "to": get_header(headers, "To"),
                    "subject": get_header(headers, "Subject"),
                    "date": get_header(headers, "Date"),
                    "snippet": msg.get("snippet", ""),
                }
            )
    except HttpError as err:
        raise format_http_error(err, "searching emails") from None
    return {"query": query, "count": len(messages), "messages": messages}


def read_email(message_id: str) -> dict[str, Any]:
    """Fetch headers and decoded body text of a single Gmail message."""
    msg_id = message_id.strip()
    if not msg_id:
        raise ValueError("message_id must not be empty.")
    service = get_gmail_service()
    try:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=msg_id, format="full")
            .execute()
        )
    except HttpError as err:
        raise format_http_error(err, "reading email") from None

    payload = msg.get("payload", {})
    headers = payload.get("headers", [])
    return {
        "message_id": msg.get("id", ""),
        "thread_id": msg.get("threadId", ""),
        "from": get_header(headers, "From"),
        "to": get_header(headers, "To"),
        "cc": get_header(headers, "Cc"),
        "subject": get_header(headers, "Subject"),
        "date": get_header(headers, "Date"),
        "snippet": msg.get("snippet", ""),
        "body": extract_body(payload),
    }


def create_draft(to: str, subject: str, body: str) -> dict[str, Any]:
    """Create a Gmail draft without sending it."""
    recipient = to.strip()
    if not recipient:
        raise ValueError("Recipient 'to' must not be empty.")
    email_msg = EmailMessage()
    email_msg["To"] = recipient
    email_msg["Subject"] = subject
    email_msg.set_content(body)
    encoded = base64.urlsafe_b64encode(email_msg.as_bytes()).decode("ascii")

    service = get_gmail_service()
    try:
        draft = (
            service.users()
            .drafts()
            .create(userId="me", body={"message": {"raw": encoded}})
            .execute()
        )
    except HttpError as err:
        raise format_http_error(err, "creating draft") from None

    return {
        "status": "draft_created",
        "draft_id": draft.get("id", ""),
        "message_id": draft.get("message", {}).get("id", ""),
        "to": recipient,
        "subject": subject,
    }

"""Helper utilities for Google Calendar date/time and free-slot calculations."""

from __future__ import annotations

from datetime import date as date_cls
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from googleapiclient.errors import HttpError

TZ_NAME = "Asia/Jerusalem"
TZ = ZoneInfo(TZ_NAME)
WORK_START_HOUR = 9
WORK_END_HOUR = 18


def format_http_error(err: HttpError, action: str) -> RuntimeError:
    """Return a safe error message for Calendar API failures."""
    status = getattr(err.resp, "status", "unknown")
    return RuntimeError(f"Google Calendar API error ({status}) while {action}.")


def parse_dt(value: str) -> datetime:
    """Parse an ISO 8601 datetime string and normalize it to Asia/Jerusalem."""
    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ)


def event_bounds(event: dict[str, Any]) -> tuple[datetime, datetime] | None:
    """Return (start, end) in Asia/Jerusalem for a busy event, or None."""
    if event.get("status") == "cancelled":
        return None
    if event.get("transparency") == "transparent":
        return None

    start_obj = event.get("start", {})
    end_obj = event.get("end", {})
    if "dateTime" in start_obj and "dateTime" in end_obj:
        return parse_dt(start_obj["dateTime"]), parse_dt(end_obj["dateTime"])
    if "date" in start_obj and "date" in end_obj:
        s_day = date_cls.fromisoformat(start_obj["date"])
        e_day = date_cls.fromisoformat(end_obj["date"])
        return (
            datetime(s_day.year, s_day.month, s_day.day, tzinfo=TZ),
            datetime(e_day.year, e_day.month, e_day.day, tzinfo=TZ),
        )
    return None


def format_event(event: dict[str, Any]) -> dict[str, str]:
    """Extract a clean summary dict from a Google Calendar event resource."""
    start_obj = event.get("start", {})
    end_obj = event.get("end", {})
    return {
        "id": event.get("id", ""),
        "title": event.get("summary", "(No title)"),
        "start": start_obj.get("dateTime") or start_obj.get("date", ""),
        "end": end_obj.get("dateTime") or end_obj.get("date", ""),
        "location": event.get("location", ""),
        "description": event.get("description", ""),
        "html_link": event.get("htmlLink", ""),
    }


def compute_free_slots(
    items: list[dict[str, Any]],
    window_start: datetime,
    window_end: datetime,
    duration_minutes: int,
) -> list[dict[str, Any]]:
    """Compute free intervals of at least duration_minutes within a window."""
    busy: list[tuple[datetime, datetime]] = []
    for item in items:
        bounds = event_bounds(item)
        if not bounds:
            continue
        start = max(bounds[0], window_start)
        end = min(bounds[1], window_end)
        if end > start:
            busy.append((start, end))

    busy.sort(key=lambda pair: pair[0])
    merged: list[tuple[datetime, datetime]] = []
    for start, end in busy:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))

    min_delta = timedelta(minutes=duration_minutes)
    slots: list[dict[str, Any]] = []
    cursor = window_start
    for start, end in merged:
        if start - cursor >= min_delta:
            slots.append(_slot_dict(cursor, start))
        cursor = max(cursor, end)
    if window_end - cursor >= min_delta:
        slots.append(_slot_dict(cursor, window_end))
    return slots


def _slot_dict(start: datetime, end: datetime) -> dict[str, Any]:
    """Format a free interval as a dictionary."""
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "minutes": int((end - start).total_seconds() // 60),
    }

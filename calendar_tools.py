"""Google Calendar tool implementations in the Asia/Jerusalem time zone."""

from __future__ import annotations

from datetime import date as date_cls
from datetime import datetime, timedelta
from typing import Any

from googleapiclient.errors import HttpError

from calendar_helpers import (
    TZ,
    TZ_NAME,
    WORK_END_HOUR,
    WORK_START_HOUR,
    compute_free_slots,
    format_event,
    format_http_error,
    parse_dt,
)
from google_auth import get_calendar_service


def list_events(days_ahead: int = 7) -> dict[str, Any]:
    """List upcoming primary calendar events for the next days_ahead days."""
    days = int(days_ahead)
    if days < 1 or days > 365:
        raise ValueError("days_ahead must be between 1 and 365.")

    now = datetime.now(TZ)
    until = now + timedelta(days=days)
    service = get_calendar_service()
    try:
        response = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=now.isoformat(),
                timeMax=until.isoformat(),
                singleEvents=True,
                orderBy="startTime",
                timeZone=TZ_NAME,
            )
            .execute()
        )
    except HttpError as err:
        raise format_http_error(err, "listing events") from None

    events = [format_event(item) for item in response.get("items", [])]
    return {
        "time_zone": TZ_NAME,
        "from": now.isoformat(),
        "to": until.isoformat(),
        "count": len(events),
        "events": events,
    }


def find_free_slots(date: str, duration_minutes: int = 30) -> dict[str, Any]:
    """Find free slots on a given YYYY-MM-DD date within 09:00-18:00 local time."""
    duration = int(duration_minutes)
    if duration < 1:
        raise ValueError("duration_minutes must be at least 1.")

    target_day = date_cls.fromisoformat(date.strip())
    window_start = datetime(
        target_day.year, target_day.month, target_day.day,
        WORK_START_HOUR, 0, tzinfo=TZ,
    )
    window_end = datetime(
        target_day.year, target_day.month, target_day.day,
        WORK_END_HOUR, 0, tzinfo=TZ,
    )
    service = get_calendar_service()
    try:
        response = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=window_start.isoformat(),
                timeMax=window_end.isoformat(),
                singleEvents=True,
                orderBy="startTime",
                timeZone=TZ_NAME,
            )
            .execute()
        )
    except HttpError as err:
        raise format_http_error(err, "finding free slots") from None

    slots = compute_free_slots(
        response.get("items", []), window_start, window_end, duration
    )
    return {
        "date": target_day.isoformat(),
        "time_zone": TZ_NAME,
        "work_hours": f"{WORK_START_HOUR:02d}:00-{WORK_END_HOUR:02d}:00",
        "duration_minutes": duration,
        "free_slots": slots,
    }


def create_event(
    title: str, start: str, end: str, description: str = ""
) -> dict[str, Any]:
    """Create a calendar event in Asia/Jerusalem time."""
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Event title must not be empty.")
    start_dt = parse_dt(start)
    end_dt = parse_dt(end)
    if end_dt <= start_dt:
        raise ValueError("Event end time must be after start time.")

    body = {
        "summary": clean_title,
        "description": description,
        "start": {"dateTime": start_dt.isoformat(), "timeZone": TZ_NAME},
        "end": {"dateTime": end_dt.isoformat(), "timeZone": TZ_NAME},
    }
    service = get_calendar_service()
    try:
        created = (
            service.events().insert(calendarId="primary", body=body).execute()
        )
    except HttpError as err:
        raise format_http_error(err, "creating event") from None

    return {
        "status": "event_created",
        "id": created.get("id", ""),
        "title": created.get("summary", clean_title),
        "start": created.get("start", {}).get("dateTime", start_dt.isoformat()),
        "end": created.get("end", {}).get("dateTime", end_dt.isoformat()),
        "time_zone": TZ_NAME,
        "html_link": created.get("htmlLink", ""),
    }

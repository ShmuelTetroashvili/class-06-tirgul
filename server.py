"""MCP server 'gmail-calendar' using FastMCP over stdio."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

import calendar_tools
import gmail_tools

mcp = FastMCP("gmail-calendar")


@mcp.tool()
def search_emails(query: str, max_results: int = 10) -> dict[str, Any]:
    """Search Gmail messages using a Gmail search query and return message summaries."""
    return gmail_tools.search_emails(query=query, max_results=max_results)


@mcp.tool()
def read_email(message_id: str) -> dict[str, Any]:
    """Read the headers and body text of a single Gmail message by its message ID."""
    return gmail_tools.read_email(message_id=message_id)


@mcp.tool()
def create_draft(to: str, subject: str, body: str) -> dict[str, Any]:
    """Create a Gmail draft email without sending it."""
    return gmail_tools.create_draft(to=to, subject=subject, body=body)


@mcp.tool()
def list_events(days_ahead: int = 7) -> dict[str, Any]:
    """List upcoming Google Calendar events for the given number of days ahead in Asia/Jerusalem time."""
    return calendar_tools.list_events(days_ahead=days_ahead)


@mcp.tool()
def find_free_slots(date: str, duration_minutes: int = 30) -> dict[str, Any]:
    """Find free calendar slots of at least duration_minutes on a YYYY-MM-DD date (09:00-18:00 Asia/Jerusalem)."""
    return calendar_tools.find_free_slots(
        date=date, duration_minutes=duration_minutes
    )


@mcp.tool()
def create_event(
    title: str, start: str, end: str, description: str = ""
) -> dict[str, Any]:
    """Create a Google Calendar event using ISO 8601 start/end times in Asia/Jerusalem time."""
    return calendar_tools.create_event(
        title=title, start=start, end=end, description=description
    )


def main() -> None:
    """Run the MCP server over stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

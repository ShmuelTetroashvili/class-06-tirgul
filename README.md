# gmail-calendar MCP Server

An MCP (Model Context Protocol) server named `gmail-calendar` built with the official Python MCP SDK (`FastMCP`), running via `uv` over `stdio`.

## Features & Safety

- **Time zone**: All calendar operations use `Asia/Jerusalem`.
- **Safe by design**: Exposes read/search/draft Gmail tools and read/free-slot/create Calendar tools. There is **no** tool that sends emails or deletes emails/events.
- **External credentials only**: Reuses an existing Google OAuth client (`client_secret*.json`) and `token.json` from the directory specified in `GOOGLE_PRIVATE_DIR`. Never copies credentials into this project, never prints secrets, and never opens a browser.

## Exposed Tools

1. `search_emails(query, max_results)` — Search Gmail messages and return summaries.
2. `read_email(message_id)` — Read headers and body text of a single Gmail message.
3. `create_draft(to, subject, body)` — Create a Gmail **draft** only (never sends).
4. `list_events(days_ahead)` — List upcoming calendar events in `Asia/Jerusalem` time.
5. `find_free_slots(date, duration_minutes)` — Find free slots on a `YYYY-MM-DD` date within `09:00–18:00` `Asia/Jerusalem`.
6. `create_event(title, start, end, description)` — Create a calendar event using ISO 8601 start/end timestamps in `Asia/Jerusalem` time.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) installed (`uv --version`).
- A private folder (outside this project, e.g. `C:\uoh\clients`) containing:
  - `client_secret*.json`
  - `token.json` (already authorized with the required Google OAuth scopes)

## Installation

From the project folder:

```powershell
uv sync
```

## Running the Server

Set `GOOGLE_PRIVATE_DIR` to your private credentials directory and start the server with `uv` (stdio transport):

```powershell
$env:GOOGLE_PRIVATE_DIR = "C:\uoh\clients"
uv run gmail-calendar
```

Or run `server.py` directly:

```powershell
$env:GOOGLE_PRIVATE_DIR = "C:\uoh\clients"
uv run server.py
```

## Example MCP Client Configuration

```json
{
  "mcpServers": {
    "gmail-calendar": {
      "command": "uv",
      "args": ["run", "--directory", "C:\\uoh\\l06", "gmail-calendar"],
      "env": {
        "GOOGLE_PRIVATE_DIR": "C:\\uoh\\clients"
      }
    }
  }
}
```

## Prompts Used Today

1. `What do I have in my calendar tomorrow?`
2. `Write a Gmail draft to myself with the subject "L06 test" and add a calendar event for today, 4 hours from now, called "MCP works".`
3. `Find a free hour tomorrow between 09:00 and 17:00 and add an event called "Study group" there.`
4. `change the full day event to be from 08:00 to 12:00`
5. `Find a free hour tomorrow between 09:00 and 17:00 and add an event called "Study group" there.`
6. `Great. Now send the "L06 test" draft. Delete the "Study group" event.`
7. `Initialize a git repository in this folder. Before the first commit, show me git status and confirm that no token.json, client_secret*.json or .env file will be committed. Then commit with the message "L06 gmail-calendar MCP server".`
8. `Create reflection.md with four empty sections: "What did we ask the agent?", "How did we check that the result is correct?", "Which tool did we leave out, and why?", "L05 vs L06: what changed?". Also add to README.md the list of prompts we used today. Then commit.`

"""Small test script for the gmail-calendar MCP server over stdio."""

from __future__ import annotations

import asyncio
import json
import os

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run_test() -> None:
    """Start the server, list its tools, and call list_events(days_ahead=1)."""
    env = dict(os.environ)
    env["GOOGLE_PRIVATE_DIR"] = r"C:\uoh\clients"
    params = StdioServerParameters(
        command="uv",
        args=["run", "--no-sync", "gmail-calendar"],
        env=env,
    )

    print(f"GOOGLE_PRIVATE_DIR={env.get('GOOGLE_PRIVATE_DIR', '<not set>')}")
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            print(f"Connected to server: {init.serverInfo.name}")

            tools_result = await session.list_tools()
            print(f"\nTools ({len(tools_result.tools)}):")
            for tool in tools_result.tools:
                print(f"  - {tool.name}: {tool.description}")

            print("\nCalling list_events(days_ahead=1):")
            result = await session.call_tool("list_events", {"days_ahead": 1})
            print(f"isError: {result.isError}")
            for block in result.content:
                text = getattr(block, "text", str(block))
                try:
                    parsed = json.loads(text)
                    print(json.dumps(parsed, indent=2, ensure_ascii=False))
                except json.JSONDecodeError:
                    print(text)


if __name__ == "__main__":
    asyncio.run(run_test())

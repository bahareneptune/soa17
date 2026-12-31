"""List and call every MCP tool without any LLM."""

import asyncio
from pathlib import Path

from fastmcp import Client

HERE = Path(__file__).parent

CALLS = {
    "weather_server.py": [("get_forecast", {"city": "Kish", "date": "2027-01-05"})],
    "ticket_server.py": [
        ("search_flights", {"origin": "Tehran", "destination": "Kish", "date": "2027-01-06"}),
        ("book_ticket", {"flight_id": "F2", "passenger_name": "Test"}),
    ],
}


async def main() -> None:
    for server, calls in CALLS.items():
        async with Client(HERE / server) as client:
            tools = await client.list_tools()
            print(f"\n=== {server}: tools = {[t.name for t in tools]}")
            for name, args in calls:
                result = await client.call_tool(name, args)
                print(f"{name}({args})\n  -> {result.content[0].text}")


if __name__ == "__main__":
    asyncio.run(main())

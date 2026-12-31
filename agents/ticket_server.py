"""MCP server 2: fake flight search and booking."""

from fastmcp import FastMCP

mcp = FastMCP("tickets")

# Prices are in Toman. Data lives in memory and resets on every run.
FLIGHTS = [
    {"flight_id": "F1", "origin": "Tehran", "destination": "Kish", "date": "2027-01-05", "time": "08:00", "price": 2_500_000, "seats": 4},
    {"flight_id": "F2", "origin": "Tehran", "destination": "Kish", "date": "2027-01-06", "time": "10:30", "price": 2_800_000, "seats": 2},
    {"flight_id": "F3", "origin": "Tehran", "destination": "Kish", "date": "2027-01-07", "time": "17:00", "price": 3_600_000, "seats": 6},
]


@mcp.tool
def search_flights(origin: str, destination: str, date: str) -> list[dict]:
    """Find flights with free seats for a route and date (YYYY-MM-DD)."""
    return [
        f for f in FLIGHTS
        if (f["origin"], f["destination"], f["date"]) == (origin, destination, date) and f["seats"] > 0
    ]


@mcp.tool
def book_ticket(flight_id: str, passenger_name: str) -> dict:
    """Book one seat on a flight."""
    for flight in FLIGHTS:
        if flight["flight_id"] == flight_id and flight["seats"] > 0:
            flight["seats"] -= 1
            return {"status": "booked", "flight_id": flight_id, "passenger": passenger_name, "date": flight["date"]}
    return {"status": "error", "message": "flight not found or full"}


if __name__ == "__main__":
    mcp.run(show_banner=False)

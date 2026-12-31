"""MCP server 1: fake weather forecasts."""

from fastmcp import FastMCP

mcp = FastMCP("weather")

# (condition, temperature in Celsius) for each (city, date)
FORECASTS = {
    ("Kish", "2027-01-05"): ("stormy", 19),
    ("Kish", "2027-01-06"): ("sunny", 24),
    ("Kish", "2027-01-07"): ("cloudy", 23),
}


@mcp.tool
def get_forecast(city: str, date: str) -> dict:
    """Get the weather forecast for a city on a date (YYYY-MM-DD)."""
    if (city, date) not in FORECASTS:
        return {"error": "no forecast for this city and date"}
    condition, temperature = FORECASTS[(city, date)]
    return {"city": city, "date": date, "condition": condition, "temperature_c": temperature}


if __name__ == "__main__":
    mcp.run(show_banner=False)

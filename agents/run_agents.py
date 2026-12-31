"""Two LLM agents, each with its own MCP server, book a flight by talking to each other."""

import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import Client
from openai import AsyncOpenAI, RateLimitError

HERE = Path(__file__).parent
MAX_TURNS = 8
MAX_TOOL_STEPS = 5
BUDGET = 3_000_000
RETRY_WAITS = (15, 30, 60)  # seconds to wait after a 429 (rate limit) error

TASK = (
    "Book one flight from Tehran to Kish for passenger Sara. Budget: 3000000 Toman. "
    "Preferred date: 2027-01-05. Other possible dates: 2027-01-06, 2027-01-07. Fly only if the weather is good."
)

TICKET_PROMPT = (
    "You are TicketAgent. You search and book flights. You cannot see the weather; WeatherAgent can. "
    "Search each date at most once. First search and propose ONE flight within budget, with its date, and ask WeatherAgent to check it. "
    "Do not book in that same message. If it is rejected, propose a flight on another date. "
    "Only after WeatherAgent replies APPROVED, book it, then report the booking and write DONE. Be brief."
)

WEATHER_PROMPT = (
    "You are WeatherAgent. You check the weather in Kish for the date TicketAgent proposes, using your tool. "
    "Start your reply with APPROVED if it is not stormy, otherwise with REJECTED, then give a short reason. "
    "You cannot book flights."
)


class Booking:
    """Facts taken from tool results, shared by both agents, so the rules do not depend on model text."""

    def __init__(self):
        self.flights = {}        # flight_id -> flight, filled by search_flights
        self.forecasts = {}      # date -> condition, filled by get_forecast
        self.approved_date = None
        self.done = False


async def ask_llm(llm: AsyncOpenAI, **request):
    """Call the model; on a rate limit, wait and try again."""
    for wait in RETRY_WAITS:
        try:
            return await llm.chat.completions.create(**request)
        except RateLimitError:
            print(f"  (rate limit, waiting {wait} seconds)")
            await asyncio.sleep(wait)
    return await llm.chat.completions.create(**request)


class Agent:
    def __init__(self, name: str, system_prompt: str, mcp_client: Client, booking: Booking):
        self.name = name
        self.mcp = mcp_client
        self.booking = booking
        self.messages = [{"role": "system", "content": system_prompt}]
        self.tools = []

    async def load_tools(self) -> None:
        """Turn the MCP tool list into the format the LLM API expects."""
        for tool in await self.mcp.list_tools():
            schema = getattr(tool, "input_schema", None) or tool.inputSchema
            self.tools.append({
                "type": "function",
                "function": {"name": tool.name, "description": tool.description, "parameters": schema},
            })

    async def reply(self, llm: AsyncOpenAI, model: str, incoming: str) -> str:
        self.messages.append({"role": "user", "content": incoming})
        seen = {}          # (tool, arguments) -> result, for this turn only
        tool_choice = "auto"
        for step in range(MAX_TOOL_STEPS):
            if step == MAX_TOOL_STEPS - 1:
                tool_choice = "none"  # last step: the model has to answer in text
            response = await ask_llm(
                llm, model=model, messages=self.messages, tools=self.tools, tool_choice=tool_choice
            )
            message = response.choices[0].message
            self.messages.append(message.model_dump(exclude_none=True))
            if not message.tool_calls:
                return message.content or "(empty answer)"
            repeated = True
            for call in message.tool_calls:
                name = call.function.name
                args = json.loads(call.function.arguments or "{}")
                key = (name, json.dumps(args, sort_keys=True))
                if key in seen:
                    result = seen[key]  # do not run the same call twice
                else:
                    repeated = False
                    result = seen[key] = await self.run_tool(name, args)
                    print(f"  [{self.name} tool] {name}({call.function.arguments}) -> {result}")
                self.messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
            if repeated:
                tool_choice = "none"  # the model is looping
        return "(too many tool calls)"

    async def run_tool(self, name: str, args: dict) -> str:
        # Safety rules enforced in code, not left to the model.
        if name == "book_ticket":
            flight = self.booking.flights.get(args.get("flight_id"))
            if self.booking.done:
                return "error: a ticket is already booked"
            if not flight or flight["date"] != self.booking.approved_date:
                return "error: WeatherAgent has not APPROVED the date of this flight"
            if flight["price"] > BUDGET:
                return "error: this flight is over budget"
        try:
            result = await self.mcp.call_tool(name, args)
            text = result.content[0].text if result.content else "[]"
            data = json.loads(text)
        except Exception as error:  # send the error back so the model can correct itself
            return f"error: {error}"
        if name == "search_flights":
            self.booking.flights.update({f["flight_id"]: f for f in data})
        elif name == "get_forecast" and "condition" in data:
            self.booking.forecasts[data["date"]] = data["condition"]
        elif name == "book_ticket" and data.get("status") == "booked":
            self.booking.done = True
        return text


async def main() -> None:
    load_dotenv(HERE / ".env")
    missing = [key for key in ("API_KEY", "BASE_URL", "MODEL") if not os.getenv(key)]
    if missing:
        raise SystemExit(f"Missing in {HERE / '.env'}: {', '.join(missing)}")
    llm = AsyncOpenAI(api_key=os.environ["API_KEY"], base_url=os.environ["BASE_URL"])
    model = os.environ["MODEL"]

    async with Client(HERE / "ticket_server.py") as tickets, Client(HERE / "weather_server.py") as weather:
        booking = Booking()
        ticket_agent = Agent("TicketAgent", TICKET_PROMPT, tickets, booking)
        weather_agent = Agent("WeatherAgent", WEATHER_PROMPT, weather, booking)
        await ticket_agent.load_tools()
        await weather_agent.load_tools()

        print(f"TASK: {TASK}\n")
        current, other, message = ticket_agent, weather_agent, TASK
        for turn in range(1, MAX_TURNS + 1):
            checked_before = set(booking.forecasts)
            answer = await current.reply(llm, model, message)
            print(f"[turn {turn}] {current.name}: {answer}\n")
            if answer in ("(too many tool calls)", "(empty answer)"):
                print("Stopped: the model did not give a usable answer.")
                break
            if current is weather_agent:
                # Approve only a date whose forecast was really checked and is not stormy.
                new_dates = set(booking.forecasts) - checked_before
                dates = new_dates or {d for d in booking.forecasts if d in message}
                approved = answer.lstrip(" *\n").startswith("APPROVED") and len(dates) == 1
                date = dates.pop() if approved else None
                booking.approved_date = date if date and booking.forecasts[date] != "stormy" else None
            elif booking.done:
                break
            message = f"{current.name} says: {answer}"
            current, other = other, current
        else:
            print("Stopped: turn limit reached.")


if __name__ == "__main__":
    asyncio.run(main())

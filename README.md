# SOA assignment

## Part A: mini ESB (`mini_esb/`)
A very small mediator inspired by Apache Synapse.

| Synapse part | File |
|---|---|
| Transport (HTTP) | `esb.py` |
| Message builders / formatters | `builders.py`, `formatters.py` |
| QoS (API key, rate limit) | `qos.py` |
| Mediators and sequence | `mediators.py` |
| Registry and endpoint | `config.json` |
| Backend service | `payment_service.py` |

Not implemented: other transports (JMS, mail, files), proxy services, event sources, scheduled tasks, caching, reliable messaging.

## Part B: two MCP servers and two agents (`agents/`)
TicketAgent (flight tools) and WeatherAgent (forecast tool) book a flight from Tehran to Kish.
The preferred date is stormy, so another date has to be chosen. Booking is blocked in code until the weather is approved.
All data is fake.

## Setup (Windows PowerShell, in the project folder)
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run part A (three terminals)
```powershell
.venv\Scripts\python.exe mini_esb\payment_service.py
.venv\Scripts\python.exe mini_esb\esb.py
.venv\Scripts\python.exe mini_esb\demo.py
```

## Run part B
```powershell
.venv\Scripts\python.exe agents\test_servers.py
copy agents\.env.example agents\.env
# edit agents\.env, then:
.venv\Scripts\python.exe agents\run_agents.py
```

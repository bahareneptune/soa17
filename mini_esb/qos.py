"""QoS: API key check, then 5 requests per minute per client."""

import json
import time
from threading import Lock

API_KEY = "demo-key"
LIMIT = 5
WINDOW_SECONDS = 60

_hits: dict[str, list[float]] = {}
_lock = Lock()


def _error(message: str, status: int) -> tuple[str, int, str]:
    body = json.dumps({"status": "error", "message": message})
    return body, status, "application/json"


def check_api_key(header_value: str) -> tuple[str, int, str] | None:
    if header_value != API_KEY:
        return _error("missing or invalid API key", 401)
    return None


def check_rate_limit(client_id: str) -> tuple[str, int, str] | None:
    now = time.time()
    with _lock:
        recent = [stamp for stamp in _hits.get(client_id, []) if now - stamp < WINDOW_SECONDS]
        if len(recent) >= LIMIT:
            _hits[client_id] = recent
            return _error("rate limit exceeded (5 requests per minute)", 429)
        recent.append(now)
        _hits[client_id] = recent
    return None

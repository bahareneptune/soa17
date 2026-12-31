"""ESB entry point. Builds the message, applies QoS, runs the sequence. Port 5000."""

import json
from pathlib import Path

from flask import Flask, Response, request

from builders import build
from formatters import format_response
from mediators import MEDIATORS
from qos import check_api_key, check_rate_limit

app = Flask(__name__)
CONFIG = json.loads((Path(__file__).parent / "config.json").read_text(encoding="utf-8"))


def _reply(body: str, status: int, mimetype: str) -> Response:
    return Response(body, status=status, mimetype=mimetype)


@app.post("/pay")
def pay():
    denied = check_api_key(request.headers.get("X-API-Key", ""))
    if denied:
        return _reply(*denied)

    client = request.headers.get("X-API-Key") or request.remote_addr or "unknown"
    limited = check_rate_limit(client)
    if limited:
        return _reply(*limited)

    try:
        ctx = build(request.get_data(), request.content_type or "")
    except (json.JSONDecodeError, ValueError, UnicodeError) as exc:
        return _reply(json.dumps({"status": "error", "message": f"could not read body: {exc}"}), 400, "application/json")

    ctx["endpoint"] = CONFIG["endpoint"]
    for name in CONFIG["sequence"]:
        step = MEDIATORS.get(name)
        if step is None:
            ctx["response"] = {"status": "error", "message": f"unknown mediator: {name}"}
            ctx["status"] = 500
            break
        step(ctx)
        if ctx.get("halt"):
            break

    print(f"[esb] POST /pay -> {ctx['status']}")
    return _reply(*format_response(ctx))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)

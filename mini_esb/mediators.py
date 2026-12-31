"""Mediation sequence steps: log, validate, transform, send."""

import requests


def log(ctx: dict) -> dict:
    print(f"[log] format={ctx['format']} body={ctx['body']}")
    return ctx


def validate(ctx: dict) -> dict:
    body = ctx["body"]
    amount = body.get("amount", body.get("price"))
    order_id = body.get("order_id")
    if amount is None or order_id in (None, ""):
        return _fail(ctx, "order_id and price or amount are required")
    if isinstance(amount, bool):
        return _fail(ctx, "amount must be a number")
    try:
        number = float(amount)
    except (TypeError, ValueError):
        return _fail(ctx, "amount must be a number")
    if number <= 0:
        return _fail(ctx, "amount must be greater than zero")
    return ctx


def transform(ctx: dict) -> dict:
    """Rename price to amount and coerce it to a number for the backend."""
    body = ctx["body"]
    if "price" in body and "amount" not in body:
        body["amount"] = body.pop("price")
    amount = body.get("amount")
    if isinstance(amount, str):
        number = float(amount)
        body["amount"] = int(number) if number.is_integer() else number
    return ctx


def send(ctx: dict) -> dict:
    payload = {"amount": ctx["body"].get("amount"), "order_id": ctx["body"].get("order_id")}
    try:
        resp = requests.post(ctx["endpoint"], json=payload, timeout=5)
        ctx["response"] = resp.json()
        ctx["status"] = resp.status_code
    except requests.RequestException as exc:
        return _fail(ctx, f"backend unreachable: {exc}")
    return ctx


def _fail(ctx: dict, message: str) -> dict:
    ctx["response"] = {"status": "error", "message": message}
    ctx["status"] = 400
    ctx["halt"] = True
    return ctx


MEDIATORS = {
    "log": log,
    "validate": validate,
    "transform": transform,
    "send": send,
}

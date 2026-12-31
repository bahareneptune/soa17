"""Fake payment backend. Accepts a charge and returns success JSON. Port 5001."""

from flask import Flask, jsonify, request

app = Flask(__name__)


@app.post("/pay")
def pay():
    data = request.get_json(silent=True) or {}
    amount = data.get("amount")
    order_id = data.get("order_id")
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not order_id:
        return jsonify({"status": "error", "message": "amount and order_id are required"}), 400
    print(f"[payment] accepted order_id={order_id} amount={amount}")
    return jsonify({"status": "success", "order_id": order_id, "amount": amount})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False, use_reloader=False)

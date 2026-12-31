"""Send a JSON call, an XML call, a bad body, a call with no key, then hit the rate limit."""

import requests

from qos import API_KEY

URL = "http://127.0.0.1:5000/pay"
HEADERS = {"X-API-Key": API_KEY, "Content-Type": "application/json"}


def show(title: str, resp: requests.Response) -> None:
    print(f"\n=== {title} ===")
    print(f"HTTP {resp.status_code}")
    print(resp.headers.get("Content-Type", ""))
    print(resp.text)


def main() -> None:
    show("JSON request", requests.post(URL, headers=HEADERS, json={"price": 19.5, "order_id": "ORD-1"}))

    xml = "<pay><price>8</price><order_id>ORD-2</order_id></pay>"
    show(
        "XML request",
        requests.post(URL, headers={"X-API-Key": API_KEY, "Content-Type": "application/xml"}, data=xml),
    )

    show("Invalid request", requests.post(URL, headers=HEADERS, json={"price": 5}))

    show(
        "Missing API key",
        requests.post(URL, headers={"Content-Type": "application/json"}, json={"price": 5, "order_id": "ORD-3"}),
    )

    print("\n=== Rate limit (5 requests per minute for this API key) ===")
    for n in range(1, 9):
        resp = requests.post(URL, headers=HEADERS, json={"price": 1, "order_id": f"ORD-R{n}"})
        print(f"extra {n}: HTTP {resp.status_code} {resp.text}")
        if resp.status_code == 429:
            break


if __name__ == "__main__":
    main()

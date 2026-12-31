"""Message builders: turn a JSON or XML request body into a Python dict."""

import json
import xml.etree.ElementTree as ET


def build(raw: bytes, content_type: str) -> dict:
    kind = "xml" if "xml" in (content_type or "").lower() else "json"
    body = _from_xml(raw) if kind == "xml" else json.loads(raw.decode() or "{}")
    if not isinstance(body, dict):
        raise ValueError("body must be an object")
    return {"format": kind, "body": body, "status": 200, "halt": False, "response": None}


def _from_xml(raw: bytes) -> dict:
    root = ET.fromstring(raw)
    return {child.tag: (child.text or "").strip() for child in list(root)}

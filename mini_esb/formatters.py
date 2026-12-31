"""Message formatters: turn the response dict back into the client's format."""

import json
import xml.etree.ElementTree as ET


def format_response(ctx: dict) -> tuple[str, int, str]:
    payload = ctx.get("response") or {}
    status = ctx.get("status", 200)
    if ctx.get("format") == "xml":
        root = ET.Element("response")
        for key, value in payload.items():
            node = ET.SubElement(root, str(key))
            node.text = "" if value is None else str(value)
        return ET.tostring(root, encoding="unicode"), status, "application/xml"
    return json.dumps(payload), status, "application/json"

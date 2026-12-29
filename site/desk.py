"""Pyodide bridge for the same trusted, synthetic, single-user order sandbox."""

import json
from pathlib import Path

from orderguard import store
from orderguard.agent import handle, snapshot

db = Path("/home/pyodide/web.sqlite")
store.initialize(db)
active = None


def reset(item):
    global active
    active = store.create(db, item)
    return snapshot(db, active)


def request(route, body):
    if route == "state":
        return {
            "session": snapshot(db, active) if active else None,
            "traceai": False,
            "model": None,
        }
    if route == "new":
        return reset(body["item"])
    order = snapshot(db, active)["order"]
    if body.get("number") != order["number"]:
        raise ValueError("This order is no longer active")
    if route == "chat" and 0 < len(body["text"].strip()) <= 500:
        command = {"type": "chat", "text": body["text"].strip()}
    elif route == "simulate" and body["mode"] in ("valid", "underpay", "currency"):
        mode = body["mode"]
        command = {
            "type": "gateway",
            "id": "pay-" + mode,
            "amount": order["amount"] - int(mode == "underpay"),
            "currency": "USD" if mode == "currency" else "AED",
        }
    elif route == "owner" and type(body.get("approve")) is bool:
        command = {"type": "owner", "review_id": body["id"], "approve": body["approve"]}
    else:
        raise ValueError("Invalid sandbox action")
    command["lang"] = body.get("lang", "en")
    handle(db, active, command)
    return snapshot(db, active)


def route_json(route, body):
    return json.dumps(request(route, json.loads(body)), ensure_ascii=False)

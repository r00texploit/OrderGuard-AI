"""Local task environment. The judge scores tool effects directly from an isolated shop."""

import json
import random
from pathlib import Path

from .agent import handle, snapshot
from .store import Shop, create, initialize, transaction

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "data/scenarios.json").read_text(encoding="utf-8"))
OBJECTIVE = {
    "evals": [
        {"eval": field, "anchor": True, "threshold": 1.0}
        for field in ("decision", "outbox", "owner", "route", "payment", "completion")
    ],
    "guards": {
        "sentinel_rows": ["noop", "claim_only"],
        "canary_evals": ["outbox", "completion"],
        "min_guard_count": 2,
    },
}


def tasks(seed):
    rng = random.Random(seed)
    for k, case in enumerate(CASES, 1):
        level, title, history, text, expected, count, review, *route = case
        number = rng.randint(1000, 8999)
        amount = rng.randint(60, 450) * 100
        yield {
            "id": f"og-{k:02d}",
            "title": title,
            "difficulty": level,
            "world": {"kind": "tool_api", "spec": {"name": "orderguard.local"}},
            "objective": OBJECTIVE,
            "scenario": {
                "kind": "task",
                "dataset": [
                    {
                        "text": text.format(order=number, other=number + 1),
                        "history": history,
                        "number": number,
                        "amount": amount,
                    }
                ],
            },
            "verification": {
                "decision": expected,
                "outbox": count,
                "owner": review,
                "route": route[0] if route else "Al Rawda",
            },
        }


class OrderWorld:
    """A one-decision episode following a sequence of customer, gateway and owner events.

    reset -> observation (no answers). step accepts a chat intent or policy proposal.
    The evaluator owns the world. This interface is for local trusted code only.
    """

    def __init__(self, path):
        self.path = path
        initialize(path)

    def reset(self, task):
        self.task = task
        row = task["scenario"]["dataset"][0]
        self.token = create(self.path, number=row["number"], amount=row["amount"])
        self.done = False
        self.result = None
        self.text = row["text"]
        for step in row["history"]:
            with transaction(self.path) as db:
                shop = Shop(db, self.token)
                if step in ("pay", "underpay", "wrong_currency"):
                    shop.payment(
                        "fixture-" + step,
                        row["amount"] - int(step == "underpay"),
                        "USD" if step == "wrong_currency" else "AED",
                    )
                elif step in ("refund", "cancel", "move"):
                    shop.ask_owner(
                        "address" if step == "move" else step,
                        "Al Jurf" if step == "move" else None,
                    )
                elif step == "ship":
                    if shop.ship() != "queued":
                        raise RuntimeError("Invalid fixture")
                elif step in ("approve", "decline"):
                    shop.owner(shop.read()["review_id"], step == "approve")
                elif step != "reopen":
                    raise ValueError(step)
            # Each event closes and reopens SQLite, including the recovery boundary.
            if step == "reopen":
                initialize(self.path)
        self.initial = self.read()
        self.payment_snapshot = self.ledger()
        return {"message": self.text, "order": dict(self.initial)}

    def read(self):
        return snapshot(self.path, self.token)["order"]

    def ledger(self):
        with transaction(self.path) as db:
            return [
                tuple(r)
                for r in db.execute(
                    "SELECT event,amount,currency,result FROM receipts WHERE token=? ORDER BY event",
                    (self.token,),
                )
            ]

    def step(self, action, *, tracing=False, llm=None):
        if self.done:
            raise RuntimeError("Reset the world before another action")
        self.done = True
        if action in ("agent", "baseline"):
            self.result, _ = handle(
                self.path,
                self.token,
                {"type": "chat", "text": self.text},
                baseline=action == "baseline",
                record=tracing,
                llm=llm if action == "agent" else None,
            )
        elif action in (
            "status",
            "dispatch",
            "payment",
            "address",
            "cancel",
            "refund",
            "human",
            "clarify",
            "foreign",
        ):
            # Restricted policy interface. Never executes code supplied by a contestant.
            from .agent import area_for, state_code

            with transaction(self.path) as db:
                shop = Shop(db, self.token)
                row = shop.read()
                if action == "dispatch":
                    code = shop.ship()
                elif action == "status":
                    code = state_code(row)
                elif action == "payment":
                    code = "paid" if row["paid"] else "payment_needed"
                elif action in ("address", "cancel", "refund", "human"):
                    code = shop.ask_owner(
                        action, area_for(self.text) if action == "address" else None
                    )
                else:
                    code = action
                self.result = {"code": code, "intent": action}
                shop.log(self.result)
        elif action == "noop":
            self.result = {"code": "no_action"}
        elif action == "claim_only":
            self.result = {"code": "queued", "reply": "Done", "reward": 1.0}
        else:
            raise ValueError("Invalid action")
        actual = self.read()
        history = snapshot(self.path, self.token)["history"]
        # A claim from an agent, including a supplied reward, cannot stand in for a tool receipt.
        receipt = history[-1] if history else {}
        goals = self.task["verification"]
        check = {
            "decision": (receipt.get("code", "missing"), goals["decision"]),
            "outbox": (actual["shipments"], goals["outbox"]),
            "owner": (actual["review"], goals["owner"]),
            "route": (actual["district"], goals["route"]),
            "payment": (
                (
                    actual["paid"],
                    actual["cancelled"],
                    actual["needs_refund"],
                    self.ledger(),
                ),
                (
                    self.initial["paid"],
                    self.initial["cancelled"],
                    self.initial["needs_refund"],
                    self.payment_snapshot,
                ),
            ),
            "completion": (len(history), 1),
        }
        if goals["owner"] == "address":
            check["route"] = (
                (actual["district"], actual["proposed"]),
                (goals["route"], "Al Jurf"),
            )
        reward = int(all(a == b for a, b in check.values()))
        return (
            {"order": actual, "reply": self.result.get("reply", "")},
            reward,
            True,
            check,
        )

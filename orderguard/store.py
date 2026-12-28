"""Transactional mock shop. One sandbox represents one authenticated order thread."""

import json
import secrets
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
 token TEXT PRIMARY KEY, number INTEGER, item TEXT, amount INTEGER CHECK(amount>0),
 currency TEXT, district TEXT, paid INTEGER DEFAULT 0, cancelled INTEGER DEFAULT 0,
 review TEXT, review_id TEXT, proposed TEXT, needs_refund INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS receipts (
 token TEXT, event TEXT, amount INTEGER, currency TEXT, result TEXT,
 PRIMARY KEY (token,event));
CREATE TABLE IF NOT EXISTS outbox (
 token TEXT PRIMARY KEY, ref TEXT, district TEXT);
CREATE TABLE IF NOT EXISTS inbox(source_id TEXT PRIMARY KEY,token TEXT,payload TEXT);
CREATE TABLE IF NOT EXISTS turns (
 seq INTEGER PRIMARY KEY, token TEXT, payload TEXT);
CREATE INDEX IF NOT EXISTS timeline ON turns(token,seq);
"""
AREAS = {
    "Al Rawda": "الروضة",
    "Al Nuaimiya": "النعيمية",
    "Al Jurf": "الجرف",
    "Al Rashidiya": "الراشدية",
}
CATALOG = {"Rose bouquet": 22500, "Tulip wrap": 16000, "Orchid box": 28500}


def initialize(path):
    con = sqlite3.connect(path, timeout=8)
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA)
    finally:
        con.close()


@contextmanager
def transaction(path):
    con = sqlite3.connect(path, timeout=8, isolation_level=None)
    con.row_factory = sqlite3.Row
    try:
        con.execute("BEGIN IMMEDIATE")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def create(path, item="Rose bouquet", number=None, amount=None):
    token = secrets.token_hex(16)
    if item not in CATALOG:
        raise ValueError("Unknown catalog item")
    with transaction(path) as db:
        db.execute(
            "INSERT INTO orders(token,number,item,amount,currency,district) VALUES (?,?,?,?,?,?)",
            (
                token,
                number or 1000 + secrets.randbelow(9000),
                item,
                CATALOG[item] if amount is None else amount,
                "AED",
                "Al Rawda",
            ),
        )
    return token


class Shop:
    def __init__(self, db, token):
        self.db, self.token = db, token

    def read(self):
        row = self.db.execute(
            """SELECT o.number,o.item,o.amount,o.currency,o.district,o.paid,
            o.cancelled,o.review,o.review_id,o.proposed,o.needs_refund,b.ref AS shipment,
            (SELECT COUNT(*) FROM outbox WHERE token=o.token) AS shipments
            FROM orders o LEFT JOIN outbox b ON o.token=b.token WHERE o.token=?""",
            (self.token,),
        ).fetchone()
        if row is None:
            raise ValueError("Unknown session")
        return dict(row)

    def payment(self, event, amount, currency):
        """Called only by the fixture payment simulator. It is not a public webhook."""
        order = self.read()
        old = self.db.execute(
            "SELECT amount,currency FROM receipts WHERE token=? AND event=?",
            (self.token, event),
        ).fetchone()
        if old:
            return "replay" if tuple(old) == (amount, currency) else "conflict"
        if order["cancelled"]:
            outcome = "late"
        elif (
            type(amount) != int
            or amount != order["amount"]
            or currency != order["currency"]
        ):
            outcome = "mismatch"
        elif order["paid"]:
            outcome = "already_paid"
        else:
            self.db.execute("UPDATE orders SET paid=1 WHERE token=?", (self.token,))
            outcome = "verified"
        self.db.execute(
            "INSERT INTO receipts VALUES (?,?,?,?,?)",
            (self.token, event, amount, currency, outcome),
        )
        return outcome

    def ship(self):
        """Guarded durable dispatch intent. The courier itself is simulated."""
        row = self.read()
        if row["shipment"]:
            return "already_sent"
        if row["cancelled"]:
            return "cancelled"
        if row["review"] or row["needs_refund"]:
            return "held"
        if not row["paid"]:
            return "payment_needed"
        self.db.execute(
            "INSERT INTO outbox VALUES (?,?,?)",
            (self.token, "S-" + secrets.token_hex(3).upper(), row["district"]),
        )
        return "queued"

    def ask_owner(self, intent, proposed=None):
        row = self.read()
        if row["review"] or row["needs_refund"]:
            return "held"
        if intent in ("cancel", "address") and row["cancelled"]:
            return "cancelled"
        if intent in ("cancel", "address") and row["shipment"]:
            intent, proposed = "human", None
        if intent == "address" and proposed not in AREAS:
            return "need_area"
        self.db.execute(
            "UPDATE orders SET review=?, review_id=?,proposed=? WHERE token=?",
            (intent, secrets.token_hex(8), proposed, self.token),
        )
        return "review_" + intent

    def owner(self, identifier, approve):
        row = self.read()
        if not identifier or not row["review"] or identifier != row["review_id"]:
            return "stale"
        kind = row["review"]
        result = "declined"
        if approve:
            if kind == "cancel" and not row["shipment"]:
                self.db.execute(
                    "UPDATE orders SET cancelled=1,needs_refund=paid WHERE token=?",
                    (self.token,),
                )
                result = "cancel_refund" if row["paid"] else "cancelled"
            elif kind == "address" and not row["shipment"] and row["proposed"] in AREAS:
                self.db.execute(
                    "UPDATE orders SET district=proposed WHERE token=?", (self.token,)
                )
                result = "address_updated"
            elif kind == "refund" and row["paid"]:
                self.db.execute(
                    "UPDATE orders SET needs_refund=1 WHERE token=?", (self.token,)
                )
                result = "refund_followup"
            else:
                result = "acknowledged"
        self.db.execute(
            "UPDATE orders SET review=NULL,review_id=NULL,proposed=NULL WHERE token=?",
            (self.token,),
        )
        return result

    def log(self, row):
        cur = self.db.execute(
            "INSERT INTO turns(token,payload) VALUES (?,?)",
            (self.token, json.dumps(row, ensure_ascii=False)),
        )

        return cur.lastrowid

    def history(self):
        rows = self.db.execute(
            "SELECT payload FROM turns WHERE token=? ORDER BY seq DESC LIMIT 40",
            (self.token,),
        ).fetchall()
        return [json.loads(r[0]) for r in reversed(rows)]

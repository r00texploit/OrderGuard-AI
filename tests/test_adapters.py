"""Replay signed synthetic inputs against a fresh local database."""

import hmac
import importlib.util
import json
import secrets
import tempfile
import time
import unittest
from pathlib import Path

from orderguard import store
from orderguard.adapters import Binding, stripe_test, whatsapp
from orderguard.agent import snapshot

SDK = importlib.util.find_spec("stripe") is not None


class Sandbox(unittest.TestCase):
    def setUp(self):
        f = tempfile.TemporaryDirectory()
        self.addCleanup(f.cleanup)
        self.db = Path(f.name) / "test.sqlite"
        store.initialize(self.db)
        self.binding = Binding(
            store.create(self.db), "test-line", "test-contact", "pi_fixture"
        )
        self.meta = secrets.token_bytes(32)
        self.stripe = secrets.token_hex(24)

    def wa(
        self, mid="wamid.test", sender="test-contact", text="أرسل الطلب", tamper=False
    ):
        value = {
            "messaging_product": "whatsapp",
            "metadata": {"phone_number_id": "test-line"},
            "messages": [
                {"id": mid, "type": "text", "from": sender, "text": {"body": text}}
            ],
        }
        raw = json.dumps(
            {
                "object": "whatsapp_business_account",
                "entry": [{"changes": [{"field": "messages", "value": value}]}],
            }
        ).encode()
        sig = "sha256=" + hmac.digest(self.meta, raw, "sha256").hex()
        return whatsapp(self.db, self.binding, raw + b" " * tamper, sig, self.meta)

    def pay(self, eid="evt_test", tamper=False, live=False, age=0, **updates):
        obj = {
            "id": self.binding.payment_intent,
            "object": "payment_intent",
            "amount_received": 22500,
            "currency": "aed",
            "status": "succeeded",
            "livemode": False,
            **updates,
        }
        raw = json.dumps(
            {
                "id": eid,
                "object": "event",
                "type": "payment_intent.succeeded",
                "data": {"object": obj},
                "livemode": live,
            }
        ).encode()
        ts = int(time.time()) - age
        sig = hmac.digest(
            self.stripe.encode(), str(ts).encode() + b"." + raw, "sha256"
        ).hex()
        return stripe_test(
            self.db, self.binding, raw + b" " * tamper, f"t={ts},v1={sig}", self.stripe
        )[0]["code"]

    def test_bound_message(self):
        for opts in [
            {"sender": "other"},
            {"tamper": True},
            {"mid": ""},
            {"text": "  "},
        ]:
            with self.assertRaises(ValueError):
                self.wa(**opts)
        self.assertEqual(self.wa()[0]["code"], "payment_needed")
        self.wa()
        self.assertEqual(len(snapshot(self.db, self.binding.token)["history"]), 1)

    @unittest.skipUnless(SDK, "Install requirements-hooks.txt")
    def test_signature_time_binding_mode_and_shape(self):
        for opts in [
            {"id": "pi_other"},
            {"live": True},
            {"livemode": True},
            {"status": "processing"},
            {"amount_received": True},
            {"tamper": True},
            {"age": 600},
        ]:
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                self.pay(**opts)
        self.assertFalse(snapshot(self.db, self.binding.token)["order"]["paid"])

    @unittest.skipUnless(SDK, "Install requirements-hooks.txt")
    def test_claim_mismatch_payment_and_retry(self):
        # An inbound message delivered twice, even across payment, must not ship.
        self.assertEqual(self.wa()[0]["code"], "payment_needed")
        self.assertEqual(self.pay("evt_low", amount_received=22499), "mismatch")
        self.assertEqual(self.pay("evt_usd", currency="usd"), "mismatch")
        self.assertEqual(self.pay(), "verified")
        self.assertEqual(self.pay(), "replay")
        self.assertEqual(self.pay("evt_more"), "already_paid")
        self.assertEqual(self.wa()[1]["shipments"], 0)
        self.assertEqual(self.wa("wamid.next")[0]["code"], "queued")
        self.assertEqual(self.wa("wamid.next")[1]["shipments"], 1)
        self.assertEqual(self.wa("wamid.new")[0]["code"], "already_sent")

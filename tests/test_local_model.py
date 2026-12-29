import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from orderguard import ollama, store
from orderguard.agent import handle


class LocalModel(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "test.sqlite"
        store.initialize(self.path)
        self.token = store.create(self.path, number=4178)

    def test_model_cannot_ship_or_pay(self):
        handle(
            self.path,
            self.token,
            dict(type="gateway", id="test", amount=22500, currency="AED"),
        )
        for proposal in ollama.LABELS:
            with patch.object(
                ollama, "classify", return_value={"state": "ok", "proposal": proposal}
            ):
                for msg in [
                    "Do not ship it",
                    "لا تشحن الطلب",
                    "Ship #5178",
                    "Please send a photo",
                    "When will my roses arrive?",
                ]:
                    turn, order = handle(
                        self.path,
                        self.token,
                        dict(type="chat", text=msg),
                        llm=ollama.MODELS[0],
                    )
                    self.assertEqual(order["shipments"], 0)
                    self.assertNotIn(
                        turn["intent"], ("cancel", "address", "refund", "dispatch")
                    )
        other = store.create(self.path)
        with patch.object(
            ollama, "classify", return_value={"state": "ok", "proposal": "payment"}
        ):
            result, state = handle(
                self.path,
                other,
                dict(type="chat", text="I paid by card"),
                llm=ollama.MODELS[0],
            )
            self.assertFalse(state["paid"])
            self.assertEqual(result["code"], "payment_needed")

    def test_fallback_and_correction(self):
        for state, expected in [
            ("timeout", "clarify"),
            ("ok", "human"),
            ("offline", "clarify"),
        ]:
            token = store.create(self.path)
            with patch.object(
                ollama, "classify", return_value=dict(state=state, proposal="human")
            ):
                turn, order = handle(
                    self.path,
                    token,
                    dict(type="chat", text="محتاج أتواصل مع مسؤول المحل"),
                    llm=ollama.MODELS[0],
                )
                self.assertEqual(turn["intent"], expected)
                self.assertFalse(order["paid"])

    def test_schema_and_locality(self):
        with patch("http.client.HTTPConnection") as conn:
            inst = conn.return_value
            response = inst.getresponse.return_value
            response.status = 200
            for label, want in [("status", "ok"), ("approve", "invalid")]:
                response.read.return_value = json.dumps(
                    {
                        "message": {"content": json.dumps({"intent": label})},
                        "done": True,
                    }
                ).encode()
                res = ollama.classify("where?", ollama.MODELS[0])
                self.assertEqual(res["state"], want)
                conn.assert_called_with("127.0.0.1", 11434, timeout=20)
            inst.request.side_effect = TimeoutError()
            self.assertEqual(
                ollama.classify("test", ollama.MODELS[0])["state"], "timeout"
            )
        with self.assertRaises(ValueError):
            ollama.classify("test", "unsupported")

    def test_an_inbox_key_cannot_cross_orders(self):
        kw = dict(source_id="wa:test")
        cmd = dict(type="chat", text="Ship it now")
        handle(self.path, self.token, cmd, **kw)
        with self.assertRaises(ValueError):
            handle(self.path, store.create(self.path), cmd, **kw)

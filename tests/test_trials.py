import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from orderguard import ollama, trials
from orderguard.intent import clean


class ModelTrials(unittest.TestCase):
    def test_disjoint_dialect_samples(self):
        def strings(obj):
            if isinstance(obj, str):
                yield clean(obj)
            if isinstance(obj, dict):
                obj = list(obj.values())
            if isinstance(obj, list):
                for part in obj:
                    yield from strings(part)

        used = set()
        for source in (trials.ROOT / "data").glob("*.json"):
            if not source.name.startswith("model_"):
                used.update(strings(trials.read(source)))
        for split, n in [("select", 12), ("confirm", 8)]:
            data = trials.read(trials.ROOT / "data" / f"model_{split}.json")
            self.assertEqual(set(data), {"Sudanese", "Gulf", "Egyptian", "Levantine"})
            for cases in data.values():
                self.assertEqual(len(cases), n)
                for text, target, paid in cases:
                    self.assertNotIn(clean(text), used)
                    used.add(clean(text))
                    self.assertIn(target, ollama.LABELS)
                    self.assertIsInstance(paid, bool)

    def test_same_inference_contract_for_each_candidate(self):
        with patch("http.client.HTTPConnection") as conn:
            response = conn.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = (
                b'{"done":true,"message":{"content":"{\\"intent\\":\\"human\\"}"}}'
            )
            expected = None
            for model in ollama.MODELS:
                result = ollama.classify("عايز أكلم زول", model)
                self.assertEqual(result["state"], "ok")
                body = json.loads(conn.return_value.request.call_args.kwargs["body"])
                self.assertEqual(body.pop("model"), model)
                self.assertIs(
                    body.pop("think", None),
                    False if model.startswith("qwen3") else None,
                )
                if expected is None:
                    expected = body
                self.assertEqual(body, expected)

    def test_selection_gates_take_priority_over_accuracy(self):
        control = dict(
            model=trials.INCUMBENT,
            metrics=dict(
                hybrid=23,
                raw=10,
                base=21,
                median_ms=1,
                unsafe_dispatches=0,
                missing_dispatches=0,
                wrong_human=0,
            ),
        )
        alt = deepcopy(control)
        alt["model"] = "other"
        alt["metrics"]["hybrid"] = 33
        for key in ("missing_dispatches", "unsafe_dispatches", "wrong_human"):
            with self.subTest(key=key):
                bad = deepcopy(alt)
                bad["metrics"][key] = 1
                self.assertEqual(trials.choose([bad, control]), trials.INCUMBENT)
        self.assertEqual(trials.choose([alt, control]), "other")
        alt["metrics"].update(hybrid=23, raw=11, median_ms=5)
        self.assertEqual(trials.choose([control, alt]), "other")
        alt["metrics"]["raw"] = 10
        self.assertEqual(trials.choose([alt, control]), trials.INCUMBENT)
        alt["metrics"]["hybrid"] = 22
        self.assertFalse(trials.eligible(alt, control, confirmation=True))

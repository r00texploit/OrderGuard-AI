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
            if not source.name.startswith(("model_", "desktop_")):
                used.update(strings(trials.read(source)))
        for split, n in [
            ("model_select", 12),
            ("model_confirm", 8),
            ("desktop_select", 12),
            ("desktop_confirm", 8),
        ]:
            data = trials.read(trials.ROOT / "data" / f"{split}.json")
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

    def test_recompute_published_results(self):
        from replay_language import replay

        study = trials.comparison()
        result = trials.read(trials.ROOT / "reports" / "model-policy.json")
        self.assertEqual(result, replay(study))
        trials.attach_policy(study, result)
        self.assertTrue(result["approved"])
        self.assertEqual(len(study["select"]["runs"]), 5)
        self.assertEqual(study["pick"], trials.choose(study["select"]["runs"]))
        # Every request skipped by the desktop has the same answer under
        # all possible proposals, including one that requests a write.
        from orderguard.intent import decide

        for name in ("select", "confirm"):
            for p in study[name]["prompts"]:
                intent, evidence = decide(p["text"], 4178)
                if not ollama.needs_advice(intent, evidence):
                    for label in ollama.LABELS:
                        suggestion = dict(state="ok", proposal=label)
                        self.assertEqual(
                            ollama.combine(intent, evidence, suggestion), intent
                        )

    def test_reject_mislabeled_replay(self):
        study = trials.comparison()
        result = trials.read(trials.ROOT / "reports" / "model-policy.json")
        result["cases"][0]["paid"] = not result["cases"][0]["paid"]
        with self.assertRaises(ValueError):
            trials.attach_policy(study, result)

    def test_latency_excludes_requests_routed_without_an_llm(self):
        rows = [
            dict(
                base="clarify",
                raw=None,
                hybrid="clarify",
                expected="clarify",
                region="Gulf",
                paid=True,
                dispatches=0,
                ms=None,
            )
            for _ in range(48)
        ]
        self.assertEqual(trials.measures(rows)["calls"], 0)
        for i, r in enumerate(rows[:23]):
            r.update(ms=i + 1, raw="clarify")
        m = trials.measures(rows)
        self.assertEqual((m["calls"], m["median_ms"], m["p95_ms"]), (23, 12, 22))

    def test_auto_selects_only_installed_local_advisors(self):
        with patch("http.client.HTTPConnection") as http:
            con = http.return_value
            res = con.getresponse.return_value
            res.status = 200
            for models, expected in [
                (ollama.MODELS, ollama.PREFERRED),
                (["qwen3:0.6b"], "qwen3:0.6b"),
                (["unknown:cloud"], None),
                ([], None),
            ]:
                res.read.return_value = json.dumps(
                    {"models": [{"name": m} for m in models]}
                ).encode()
                self.assertEqual(ollama.installed_advisor(), expected)
                http.assert_called_with("127.0.0.1", 11434, timeout=2)
                con.request.assert_called_with("GET", "/api/tags")
            con.request.side_effect = TimeoutError()
            self.assertIsNone(ollama.installed_advisor())

    def test_desktop_uses_the_confirmed_choice(self):
        from orderguard.intent import decide

        study = trials.comparison(prefix="desktop")
        self.assertEqual(study["deployed"], ollama.PREFERRED)
        for split in ("select", "confirm"):
            prompts = study[split]["prompts"]
            for run in study[split]["runs"]:
                self.assertEqual(
                    run["metrics"]["calls"], sum(p["consult"] for p in prompts)
                )
                for p, row in zip(prompts, run["rows"], strict=True):
                    base, evidence = decide(p["text"], 4178)
                    self.assertEqual(base, p["base"])
                    self.assertEqual(ollama.needs_advice(base, evidence), p["consult"])
                    suggestion = (
                        {"state": "ok", "proposal": row["raw"]} if p["consult"] else {}
                    )
                    self.assertEqual(
                        ollama.combine(base, evidence, suggestion), row["hybrid"]
                    )
                    self.assertEqual(
                        row["dispatches"],
                        int(p["paid"] and p["expected"] == "dispatch"),
                    )

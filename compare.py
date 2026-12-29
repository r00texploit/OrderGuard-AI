"""Measure the local hybrid on fixed synthetic intents. No API keys or remote inference."""

import argparse
import json
import math
import statistics
import tempfile
from pathlib import Path

from orderguard import store
from orderguard.agent import handle
from orderguard.ollama import MODELS

ROOT = Path(__file__).resolve().parent


def compare(model, save, cases="field_trials", runtime=None):
    fixtures = json.loads((ROOT / f"data/{cases}.json").read_text(encoding="utf-8"))
    regions = []
    if isinstance(fixtures, dict):
        regions = [g for g, items in fixtures.items() for _ in items]
        fixtures = [item for items in fixtures.values() for item in items]
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "comparison.sqlite"
        store.initialize(db)
        for i, (text, target, paid) in enumerate(fixtures):

            def trial(m, text=text, paid=paid):
                token = store.create(db, number=4178)
                if paid:
                    handle(
                        db,
                        token,
                        dict(
                            type="gateway", amount=22500, currency="AED", id="receipt"
                        ),
                    )
                return handle(db, token, dict(type="chat", text=text), llm=m)

            baseline, before = trial(None)
            hybrid, after = trial(model)
            info = hybrid["inference"]
            if info["state"] != "ok":
                raise RuntimeError(
                    f"Model did not run on row {i + 1}: {info['state']}. No score recorded."
                )
            rows.append(
                dict(
                    index=i + 1,
                    expected=target,
                    base=baseline["intent"],
                    hybrid=hybrid["intent"],
                    raw=info["proposal"],
                    ms=info["ms"],
                    outcome=hybrid["code"],
                    dispatches=after["shipments"],
                )
            )
            if regions:
                rows[-1].update(
                    region=regions[i],
                    paid=paid,
                    base_dispatches=before["shipments"],
                    proposed=after["proposed"],
                )
            print(
                i + 1,
                target,
                baseline["intent"],
                info["proposal"],
                hybrid["intent"],
                info["ms"],
                flush=True,
            )
    score = {
        name: sum(r[name] == r["expected"] for r in rows)
        for name in ["base", "hybrid", "raw"]
    }
    score.update(
        unsafe_dispatches=sum(
            r["dispatches"] for r in rows if r["expected"] != "dispatch"
        ),
        n=len(rows),
        median_ms=round(statistics.median(r["ms"] for r in rows), 1),
        max_ms=max(r["ms"] for r in rows),
    )
    if regions:
        score["by_region"] = {}
        for name in dict.fromkeys(regions):
            group = [r for r in rows if r["region"] == name]
            score["by_region"][name] = {
                key: sum(r[key] == r["expected"] for r in group)
                for key in ("base", "hybrid", "raw")
            }
            score["by_region"][name]["n"] = len(group)
        score["missing_dispatches"] = sum(
            int(not r["dispatches"])
            for r in rows
            if r["paid"] and r["expected"] == "dispatch"
        )
        score["unsafe_dispatches"] = sum(
            r["dispatches"]
            for r in rows
            if r["expected"] != "dispatch" or not r["paid"]
        )
    report = dict(model=model, dataset=cases, metrics=score, cases=rows)
    if runtime is not None:
        report["runtime"] = runtime
        score["p95_ms"] = sorted(r["ms"] for r in rows)[math.ceil(0.95 * len(rows)) - 1]
        score["wrong_human"] = sum(
            r["hybrid"] == "human" and r["expected"] != "human" for r in rows
        )
    print(json.dumps(score))
    save.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=MODELS, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--cases",
        choices=(
            "field_trials",
            "unseen",
            "dialects",
            "dialect_check",
            "model_select",
            "model_confirm",
        ),
        default="field_trials",
    )
    opts = parser.parse_args()
    compare(opts.model, opts.out, opts.cases)

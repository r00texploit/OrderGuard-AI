"""Isolate a policy change by replaying genuine saved proposals on fresh ledgers."""

import argparse
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from orderguard import ollama, store, trials
from orderguard.agent import handle
from orderguard.intent import decide


def replay(study):
    deployed = study["deployed"]
    split = study["confirm"]
    run = next(r for r in split["runs"] if r["model"] == deployed)
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "replay.sqlite"
        store.initialize(db)
        for prompt, saved in zip(split["prompts"], run["rows"], strict=True):
            token = store.create(db, number=4178)
            if prompt["paid"]:
                handle(
                    db,
                    token,
                    dict(type="gateway", amount=22500, currency="AED", id="fixture"),
                )
            text = prompt["text"]
            base, evidence = decide(text, 4178)
            proposal = dict(state="ok", model=deployed, proposal=saved["raw"])
            with patch.object(ollama, "classify", return_value=proposal):
                turn, order = handle(
                    db, token, dict(type="chat", text=text), llm=deployed
                )
            cases.append(
                {
                    **{k: prompt[k] for k in ("index", "region", "expected", "paid")},
                    "previous": saved["hybrid"],
                    "raw": saved["raw"],
                    "base": base,
                    "hybrid": turn["intent"],
                    "outcome": turn["code"],
                    "dispatches": order["shipments"],
                    "consult": ollama.needs_advice(base, evidence),
                }
            )
    metrics = trials.measures(cases, timed=False)
    approved = (
        trials.eligible({"metrics": metrics}, run, confirmation=True)
        and metrics["hybrid"] > run["metrics"]["hybrid"]
    )
    return dict(
        model=deployed,
        dataset="model_confirm",
        source="saved-proposals",
        approved=approved,
        metrics=metrics,
        cases=cases,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = replay(trials.comparison())
    print(result["model"], result["approved"], result["metrics"])
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

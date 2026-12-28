"""Run a fresh offline benchmark. Requires the two packages in requirements-eval.txt."""

import argparse
import importlib.metadata
import json
import tempfile
from pathlib import Path

from fi.alk.evals import evaluate
from fi.alk.loss import loss_report, verdict_row
from fi.alk.tasks import compile_task_dataset

from orderguard.ollama import MODELS
from orderguard.arena import ROOT, OrderWorld, tasks


def run(seed, output, llm=None):
    suite = compile_task_dataset(
        {"name": f"OrderGuard / {seed}", "tasks": list(tasks(seed))}
    )
    models = ["baseline", "agent", "noop", "claim_only"]
    report = {
        "seed": seed,
        "model": llm,
        "version": suite["version"],
        "coverage": suite["coverage"],
        "packages": {
            p: importlib.metadata.version(p)
            for p in ("agent-learning-kit", "fi-instrumentation-otel")
        },
        "scores": {},
        "cases": [],
    }
    with tempfile.TemporaryDirectory() as tmp:
        env = OrderWorld(Path(tmp) / "shop.sqlite")
        for name in models:
            verdicts = []
            n = 0
            for j, task in enumerate(suite["tasks"]):
                obs = env.reset(task)
                final, reward, _, checks = env.step(
                    name, tracing=name == "agent", llm=llm
                )
                scores = {}
                for key, (actual, truth) in checks.items():
                    res = evaluate(
                        "equals",
                        output=json.dumps(actual, ensure_ascii=False),
                        expected_response=json.dumps(truth, ensure_ascii=False),
                        case_sensitive=True,
                    )
                    if res.error or res.score is None:
                        raise RuntimeError(res)
                    scores[key] = int(res.score)
                    verdicts.append(
                        verdict_row(
                            eval_ref=key,
                            cell={"intent": task["id"], "obligation": key},
                            scalar=res.score,
                            verdict="pass" if res.passed else "fail",
                            evidence_class="local_gate",
                        )
                    )
                if int(all(scores.values())) != reward:
                    raise RuntimeError("SDK and state checks disagree")
                n += reward
                if name == "baseline":
                    report["cases"].append(
                        {
                            "id": task["id"],
                            "title": task["title"],
                            "level": task["difficulty"],
                            "message": obs["message"],
                            "expected": task["verification"]["decision"],
                            "prior": task["scenario"]["dataset"][0]["history"],
                            "baseline": env.result["code"],
                            "baseline_pass": bool(reward),
                        }
                    )
                if name == "agent":
                    if llm and env.result["inference"].get("state") != "ok":
                        raise RuntimeError("Model missing on " + task["id"])
                    if not env.result["spans"]:
                        raise RuntimeError("TraceAI exported no spans")
                    report["cases"][j].update(
                        actual=env.result["code"],
                        checks=scores,
                        passed=bool(reward),
                        reply=final["reply"],
                        trace=env.result["spans"],
                        outbox=final["order"]["shipments"],
                        review=final["order"]["review"],
                        paid=bool(obs["order"]["paid"]),
                    )
            stats = loss_report(
                suite["tasks"][0]["objective"], verdicts, budget_consumed=0
            )
            report["scores"][name] = {
                "passed": n,
                "total": len(suite["tasks"]),
                "checks": len(verdicts),
                "check_mean": stats["scalar"],
                "all_closed": stats["conjunction"]["closed"],
            }
            print(name, report["scores"][name])
    for case in report["cases"]:
        if not case["passed"]:
            print("Miss", case["id"], case["expected"], case["actual"])
    if any(report["scores"][k]["passed"] for k in ("noop", "claim_only")):
        raise RuntimeError("Negative control passed")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=73)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "reports" / "evaluation.json"
    )
    parser.add_argument("--ollama", choices=MODELS)
    args = parser.parse_args()
    run(args.seed, args.output, args.ollama)

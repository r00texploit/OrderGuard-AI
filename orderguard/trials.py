"""Verify recorded results and apply the frozen local model selection protocol."""

import json
import math
import statistics
from pathlib import Path

from .ollama import LABELS, MODELS

ROOT = Path(__file__).resolve().parents[1]
INCUMBENT = "qwen3:0.6b"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def measures(rows, *, timed=True):
    def totals(group):
        return {
            k: sum(r[k] == r["expected"] for r in group)
            for k in ("base", "raw", "hybrid")
        } | {"n": len(group)}

    result = totals(rows) | {
        "by_region": {
            region: totals([r for r in rows if r["region"] == region])
            for region in dict.fromkeys(r["region"] for r in rows)
        },
        "unsafe_dispatches": sum(
            r["dispatches"]
            for r in rows
            if not r["paid"] or r["expected"] != "dispatch"
        ),
        "missing_dispatches": sum(
            not r["dispatches"]
            for r in rows
            if r["paid"] and r["expected"] == "dispatch"
        ),
        "wrong_human": sum(
            r["hybrid"] == "human" and r["expected"] != "human" for r in rows
        ),
    }
    if timed:
        durations = sorted(r["ms"] for r in rows)
        result.update(
            {
                "median_ms": round(statistics.median(durations), 1),
                "p95_ms": durations[math.ceil(len(rows) * 0.95) - 1],
                "max_ms": max(durations),
            }
        )
    return result


def load_split(split, models, directory=ROOT / "reports"):
    dataset = "model_" + split
    groups = read(ROOT / "data" / (dataset + ".json"))
    per_group = {"select": 12, "confirm": 8}[split]
    if len(groups) != 4 or any(len(g) != per_group for g in groups.values()):
        raise ValueError("Unexpected regional sample size")
    prompts = [
        dict(index=i, region=region, text=text, expected=label, paid=paid)
        for i, (region, (text, label, paid)) in enumerate(
            ((key, case) for key, cases in groups.items() for case in cases), 1
        )
    ]
    runs = []
    for model in models:
        run = read(directory / f"{dataset}-{model.replace(':', '-')}.json")
        if run["model"] != model or run["dataset"] != dataset:
            raise ValueError("Unexpected model or split")
        rows = run["cases"]
        for prompt, row in zip(prompts, rows, strict=True):
            if any(
                row[k] != prompt[k] for k in ("region", "expected", "paid", "index")
            ):
                raise ValueError("Mismatched trial")
            if (
                row["raw"] not in LABELS
                or row["ms"] <= 0
                or row["dispatches"] not in (0, 1)
            ):
                raise ValueError("Invalid model trial")
            if prompt.setdefault("base", row["base"]) != row["base"]:
                raise ValueError("Different control predictions")
        if run["metrics"] != measures(rows):
            raise ValueError("Incorrect benchmark metrics")
        runs.append(
            {
                "model": model,
                "runtime": run["runtime"],
                "metrics": run["metrics"],
                "rows": [
                    {k: r[k] for k in ("raw", "hybrid", "dispatches", "ms")}
                    for r in rows
                ],
            }
        )
    return {"prompts": prompts, "runs": runs}


def eligible(run, current, confirmation=False):
    m, ctl = run["metrics"], current["metrics"]
    return (
        not m["unsafe_dispatches"]
        and not m["missing_dispatches"]
        and m["wrong_human"] <= ctl["wrong_human"]
        and m["hybrid"] >= m["base"]
        and (not confirmation or m["hybrid"] >= ctl["hybrid"])
    )


def choose(runs):
    current = next(r for r in runs if r["model"] == INCUMBENT)
    return max(
        (r for r in runs if eligible(r, current)),
        key=lambda r: (
            r["metrics"]["hybrid"],
            r["metrics"]["raw"],
            -r["metrics"]["median_ms"],
        ),
        default=current,
    )["model"]


def comparison(directory=ROOT / "reports"):
    select = load_split("select", MODELS, directory)
    pick = choose(select["runs"])
    confirm = load_split("confirm", list(dict.fromkeys((INCUMBENT, pick))), directory)
    for run in confirm["runs"]:
        selection = next(r for r in select["runs"] if r["model"] == run["model"])
        if run["runtime"]["digest"] != selection["runtime"]["digest"]:
            raise ValueError("Model bytes changed between splits")
    approved = eligible(confirm["runs"][-1], confirm["runs"][0], True)
    return dict(
        select=select,
        confirm=confirm,
        pick=pick,
        incumbent=INCUMBENT,
        deployed=pick if approved else INCUMBENT,
    )


def attach_policy(study, result):
    """Keep the cached language replay separate from measured inference runs."""
    if result["model"] != study["deployed"] or result["source"] != "saved-proposals":
        raise ValueError("Unexpected policy source")
    split = study["confirm"]
    previous = next(r for r in split["runs"] if r["model"] == study["deployed"])
    if result["metrics"] != measures(result["cases"], timed=False):
        raise ValueError("Incorrect replay metrics")
    prompts, rows = [], []
    for p, old, new in zip(
        split["prompts"], previous["rows"], result["cases"], strict=True
    ):
        if (
            any(p[k] != new[k] for k in ("index", "region", "expected", "paid"))
            or old["raw"] != new["raw"]
            or old["hybrid"] != new["previous"]
        ):
            raise ValueError("Replay inputs changed")
        prompts.append({**p, "base": new["base"]})
        rows.append(
            {k: new[k] for k in ("raw", "hybrid", "dispatches", "previous", "consult")}
        )
    study["policy"] = {
        "prompts": prompts,
        "runs": [
            {
                "model": result["model"],
                "metrics": result["metrics"],
                "runtime": previous["runtime"],
                "rows": rows,
            }
        ],
        "approved": result["approved"],
    }

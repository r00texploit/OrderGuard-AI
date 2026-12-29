"""Join the two captured policies to labelled fixtures without exposing any live orders."""

import json
from pathlib import Path

from .trials import attach_policy
from .trials import comparison as model_comparison

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def comparison(dataset, prefix, versions=("before", "after")):
    prompts = [
        (g, *row)
        for g, rows in read("data/" + dataset + ".json").items()
        for row in rows
    ]
    runs = [read("reports/" + prefix + "-" + build + ".json") for build in versions]
    for run in runs:
        if run["dataset"] != dataset or run["model"] != "qwen3:0.6b":
            raise ValueError("Unexpected model or dataset")
        for metric in ["base", "hybrid", "raw"]:
            if run["metrics"][metric] != sum(
                r[metric] == r["expected"] for r in run["cases"]
            ):
                raise ValueError("Incorrect count")
    result = []
    for i, (prompt, before, after) in enumerate(
        zip(prompts, runs[0]["cases"], runs[1]["cases"], strict=True), 1
    ):
        region, text, label, paid = prompt
        if not all(
            (r["index"], r["region"], r["expected"], r["paid"])
            == (i, region, label, paid)
            for r in (before, after)
        ):
            raise ValueError("Mismatched dialect trial")
        result.append(
            {
                "id": i,
                "region": region,
                "text": text,
                "expected": label,
                "paid": paid,
                "before": before["hybrid"],
                "after": after["hybrid"],
                "raw": after["raw"],
                "local": after["base"],
                "dispatches": after["dispatches"],
                "result": after["outcome"],
            }
        )
    return result


def dashboard():
    data = read("reports/evaluation.json")
    data["desktop"] = model_comparison(prefix="desktop")
    data["models"] = model_comparison()
    attach_policy(data["models"], read("reports/model-policy.json"))
    data["language"] = {
        "audit": comparison("dialect_check", "hold"),
        "development": comparison("dialects", "dialect"),
        "review": comparison("dialect_check", "hold", ("after", "replay")),
    }
    return data

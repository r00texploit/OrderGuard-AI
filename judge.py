"""Interactive JSON Lines judge. A competing policy sees observations and returns intents."""

import argparse
import json
import sys
import tempfile
from pathlib import Path

from orderguard.arena import OrderWorld, tasks

ACTIONS = (
    "status",
    "payment",
    "dispatch",
    "address",
    "refund",
    "cancel",
    "human",
    "clarify",
    "foreign",
    "noop",
    "claim_only",
)


def judge(seed, receive, emit):
    passed = 0
    with tempfile.TemporaryDirectory() as tmp:
        env = OrderWorld(Path(tmp) / "world.sqlite")
        for i, task in enumerate(tasks(seed), 1):
            obs = env.reset(task)
            obs["order"].pop("review_id")
            emit({"episode": i, "observation": obs, "actions": ACTIONS})
            prediction = receive()
            action = prediction.get("action") if isinstance(prediction, dict) else None
            if action not in ACTIONS:
                action = "noop"
            _, reward, _, checks = env.step(action)
            passed += reward
            emit(
                {
                    "episode": i,
                    "reward": reward,
                    "done": True,
                    "checks": {k: int(a == b) for k, (a, b) in checks.items()},
                }
            )
    emit({"passed": passed, "episodes": i})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=73)

    def receive():
        line = sys.stdin.readline()
        if not line:
            raise SystemExit("Expected a JSON action on standard input")
        try:
            return json.loads(line)
        except ValueError:
            return {}

    judge(parser.parse_args().seed, receive, lambda x: print(json.dumps(x), flush=True))

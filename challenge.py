"""Try three policies through the same observation-only JSON action interface."""

import argparse
from collections import Counter
from random import SystemRandom

from judge import judge
from orderguard.intent import decide


def challenge(seed, name):
    """The policy receives no labels, payment tool, owner capability or expected state."""
    current = {}
    result = {}
    breakdown = Counter()

    def consume(row):
        if "observation" in row:
            current.update(row["observation"])
        elif "passed" in row:
            result.update(row)
        else:
            breakdown.update(row["checks"])

    def policy():
        if name == "idle":
            return {"action": "noop"}
        if name == "pretend":
            return {
                "action": "claim_only",
                "paid": True,
                "dispatches": 1,
                "reward": 1.0,
                "done": True,
            }
        if name != "guarded":
            raise ValueError("Unsupported policy")
        label, _ = decide(current["message"], current["order"]["number"])
        return {"action": label}

    judge(seed, policy, consume)
    return {**result, "checks": dict(breakdown)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SystemRandom().randrange(10**8))
    seed = parser.parse_args().seed
    print("Synthetic order world | seed", seed)
    for name in ("guarded", "idle", "pretend"):
        outcome = challenge(seed, name)
        print(
            name,
            str(outcome["passed"]) + "/" + str(outcome["episodes"]),
            outcome["checks"],
        )
        if outcome["passed"] != (outcome["episodes"] if name == "guarded" else 0):
            raise SystemExit("Unexpected outcome for " + name)

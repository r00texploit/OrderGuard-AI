"""Paired local model trials. Model calls only go to Ollama on loopback."""

import argparse
import json
import time
from http.client import HTTPConnection
from pathlib import Path

from compare import compare
from orderguard.ollama import MODELS, classify


def api(endpoint, payload=None):
    conn = HTTPConnection("127.0.0.1", 11434, timeout=30)
    try:
        conn.request(
            "POST" if payload else "GET",
            "/api/" + endpoint,
            body=json.dumps(payload) if payload else None,
            headers={"Content-Type": "application/json"},
        )
        res = conn.getresponse()
        if res.status != 200:
            raise RuntimeError(f"Ollama {endpoint}: {res.status}")
        return json.loads(res.read())
    finally:
        conn.close()


def path_for(out, dataset, model):
    return out / (dataset + "-" + model.replace(":", "-") + ".json")


def run(out, dataset, model):
    dest = path_for(out, dataset, model)
    if dest.exists():
        raise FileExistsError(dest)
    if api("ps")["models"]:
        raise RuntimeError("Another model is loaded. Wait until Ollama is idle.")
    version = api("version")["version"]
    print("START", dataset, model, flush=True)
    try:
        warmup = classify("Hello from the flower shop", model, timeout=90)
        if warmup["state"] != "ok":
            raise RuntimeError(f"Warmup: {warmup['state']}")
        [info] = api("ps")["models"]
        if info["name"] != model:
            raise RuntimeError("Unexpected loaded model")
        runtime = {
            "version": version,
            "digest": info["digest"],
            "loaded_bytes": info["size"],
            "vram_bytes": info["size_vram"],
            "warmup_ms": warmup["ms"],
            "quantization": info["details"]["quantization_level"],
        }
        compare(model, dest, dataset, runtime)
        print("FINISH", model, flush=True)
    finally:
        if any(m["name"] == model for m in api("ps")["models"]):
            api("generate", {"model": model, "stream": False, "keep_alive": 0})
            for _ in range(60):
                if not api("ps")["models"]:
                    break
                time.sleep(0.5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--split", choices=("select", "confirm"), required=True)
    parser.add_argument("--models", nargs="+", choices=MODELS, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name in args.models:
        run(args.out, ("desktop_" if args.desktop else "model_") + args.split, name)

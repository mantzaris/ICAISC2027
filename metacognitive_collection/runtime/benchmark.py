import json
import time
from pathlib import Path

from src.config import Scenario
from src.model import GenerativeModel
from src.simulator import World, Episode
from src.memory import parse_belief


def main():
    root = Path(__file__).resolve().parents[1]
    start = time.monotonic()
    model = GenerativeModel(root)
    loaded = time.monotonic() - start
    table = model.build_likelihood_table("logits")
    episodes = [Episode(World(10+i, "stable", Scenario()), "attributed") for i in range(8)]
    outputs = model.generate_beliefs(episodes)
    results = []
    for episode, output in zip(episodes, outputs):
        try:
            b, note, evidence = parse_belief(output["text"], episode)
            output.update({"valid": True, "probability_state_one": float(b[1].sum().item())})
        except Exception as exc:
            output.update({"valid": False, "error": str(exc)})
        results.append(output)
    warm_start = time.monotonic()
    warm = model.generate_beliefs(episodes, decode_offset=1)
    warm_seconds = time.monotonic() - warm_start
    record = {"model_load_seconds": loaded, "likelihood_seconds": table["elapsed_seconds"], "warm_seconds": warm_seconds,
              "warm_outputs": warm,
              "batch": results, "elapsed_total": time.monotonic()-start}
    (root / "runtime" / "benchmark.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()

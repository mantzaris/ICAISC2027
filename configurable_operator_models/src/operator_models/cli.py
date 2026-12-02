"""Restartable study entry point. Scientific commands run only on RunPod."""
import argparse
import yaml

from .common import require_runpod


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    preflight = sub.add_parser("preflight")
    preflight.add_argument("--config", default="configs/development.yaml")
    preflight.add_argument("--output", default="results/manifests/preflight.json")
    data = sub.add_parser("data")
    data.add_argument("--config", default="configs/data.yaml")
    data.add_argument("--split", choices=["train", "development", "test"], required=True)
    data.add_argument("--limit-days", type=int)
    data.add_argument("--output", default="results/manifests")
    pilot = sub.add_parser("pilot")
    pilot.add_argument("--config", default="configs/development.yaml")
    pilot.add_argument("--output", default="results/manifests/pilot.json")
    pilot.add_argument("--endpoint", default="http://127.0.0.1:8000/v1")
    args = parser.parse_args()
    require_runpod()
    with open(args.config) as stream:
        config = yaml.safe_load(stream)
    if args.command == "preflight":
        from .preflight import run
        run(config, args.output)
    elif args.command == "data":
        from .data import acquire
        acquire(config, args.split, args.output, args.limit_days)
    elif args.command == "pilot":
        from .pilot import run
        run(config, args.output, args.endpoint)


if __name__ == "__main__":
    main()

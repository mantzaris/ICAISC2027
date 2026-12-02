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
    judge = sub.add_parser("pilot-auditor")
    judge.add_argument("--config", default="configs/development.yaml")
    judge.add_argument("--role", choices=["auditor_1", "auditor_2"], required=True)
    judge.add_argument("--endpoint", default="http://127.0.0.1:8000/v1")
    judge.add_argument("--output", required=True)
    judge.add_argument("--revision", default="v1")
    for stage in ("prepare", "freeze", "label", "train", "reference", "compact", "render", "audit", "sensitivity", "analyze", "figures", "presentation"):
        command = sub.add_parser(stage)
        command.add_argument("--config", default="configs/protocol.yaml")
        command.add_argument("--data-config", default="configs/data.yaml")
        if stage == "freeze":
            command.add_argument("--phase", choices=["design", "evaluation"], required=True)
            command.add_argument("--source-commit", required=True)
        if stage == "label":
            command.add_argument("--split", choices=["train", "development"], required=True)
            command.add_argument("--endpoint", default="http://127.0.0.1:8000/v1")
        if stage in ("label", "train"):
            command.add_argument("--resume", action="store_true", help="Stages always validate and resume immutable shards/checkpoints")
        if stage in ("reference", "render", "audit", "sensitivity", "presentation"):
            command.add_argument("--endpoint", default="http://127.0.0.1:8000/v1")
        if stage in ("audit", "presentation"):
            command.add_argument("--role", choices=["auditor_1", "auditor_2"], required=True)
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
    elif args.command == "pilot-auditor":
        from .audit import pilot_auditor
        pilot_auditor(config, args.role, args.endpoint, args.output, args.revision)
    else:
        with open(args.data_config) as stream:
            data_config = yaml.safe_load(stream)
        if args.command == "prepare":
            from .protocol import prepare
            prepare(config, data_config)
        elif args.command == "freeze":
            from .protocol import freeze
            import json
            print(json.dumps(freeze(config, data_config, args.phase, args.source_commit), indent=2))
        elif args.command == "label":
            from .labeling import label_split
            label_split(config, data_config, args.split, args.endpoint)
        elif args.command == "train":
            from .protocol import require_design
            from .labeling import load_labels
            from .training import fit_all
            from .common import write_json
            require_design(config)
            train_pairs, train_q, _ = load_labels("train")
            dev_pairs, dev_q, _ = load_labels("development")
            result = fit_all(config, train_pairs, train_q, dev_pairs, dev_q)
            write_json("results/manifests/training_selection.json", result)
        elif args.command == "reference":
            from .evaluation import reference
            reference(config, data_config, args.endpoint)
        elif args.command == "compact":
            from .evaluation import compact
            compact(config, data_config)
        elif args.command == "render":
            from .audit import render
            render(config, args.endpoint)
        elif args.command == "audit":
            from .audit import audit_final
            audit_final(config, args.role, args.endpoint)
        elif args.command == "sensitivity":
            from .evaluation import sensitivity
            sensitivity(config, args.endpoint)
        elif args.command == "analyze":
            from .analysis import analyze
            analyze(config, data_config)
        elif args.command == "figures":
            from .figures import build_figures
            build_figures(config)
        elif args.command == "presentation":
            from .presentation import audit_presentation
            audit_presentation(config, args.endpoint, args.role)


if __name__ == "__main__":
    main()

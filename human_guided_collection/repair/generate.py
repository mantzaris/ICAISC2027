"""Precompute a common editor channel; policies cannot inspect unopened records."""
import argparse
import json
import time
import torch
from study.common import ROOT, now, digest, write_json, tensor, check_deadline
from study.model import Generator
from followup.entailment import Entailment
from .data import synthetic, native_snapshots, cases
from .actors import public_view, messages, schema, parse, seed


def load_cases(split, synthetic_count):
    return cases(synthetic(split, synthetic_count)) + cases(native_snapshots(split))


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--split", choices=("development", "evaluation"), required=True)
    parser.add_argument("--model", choices=("primary", "secondary"), default="primary")
    args = parser.parse_args()
    if args.split == "evaluation":
        from .freeze import verify
        protocol = verify(); count = protocol["synthetic_evaluation_contexts"]
    else: count = 64
    all_cases = load_cases(args.split, count)
    path = ROOT / "runs/repair" / f"editor_{args.split}_{args.model}.json"
    output = json.loads(path.read_text()) if path.exists() else {}
    pending = [(c, t) for c in all_cases for t in range(2) if c.key + f":r{t}" not in output]
    if pending:
        model = Generator(label=args.model); nli = Entailment(); started = time.time()
        for start in range(0, len(pending), 64):
            check_deadline(); batch = pending[start:start + 64]
            views = [public_view(c, t) for c, t in batch]
            records = model.generate([messages(v, t) for v, (_, t) in zip(views, batch)],
                [seed(c.key, t) for c, t in batch], schemas=[schema(t) for _, t in batch], max_tokens=192)
            parsed = [parse(r, v, t) for r, v, (_, t) in zip(records, views, batch)]
            scores = iter(nli.score([[p["quote"], p["claim"]] for p, _ in parsed if p]))
            for (c, t), v, record, (proposal, status) in zip(batch, views, records, parsed):
                score = next(scores) if proposal else None
                accepted = bool(proposal and score["accepted"])
                output[c.key + f":r{t}"] = dict(view=v, input_sha256=digest(v), generation=record,
                    proposal=proposal, nli=score, status="accepted" if accepted else "semantic_rejection" if proposal else status,
                    output=proposal["bit"] if accepted else 2)
            write_json(path, output)
            write_json(ROOT / "repair/generation_checkpoint.json", dict(updated_utc=now(), split=args.split,
                model=args.model, done=len(output), total=2 * len(all_cases), fresh_calls=model.fresh_calls,
                fresh_tokens=model.fresh_tokens, seconds=time.time() - started))
    confusion = torch.full((2, 2, 3), .5, device="cuda", dtype=torch.float64)
    counts = torch.zeros((2, 2, 3), device="cuda", dtype=torch.float64)
    for c in all_cases:
        for topic, r in enumerate(c.reports): counts[topic, r["declared_bit"], output[c.key + f":r{topic}"]["output"]] += 1
    confusion += counts; confusion /= confusion.sum(-1, keepdim=True)
    summary = dict(completed_utc=now(), split=args.split, model=args.model, cases=len(all_cases),
        inputs=len(output), response_sha256=digest(path.read_bytes()), counts=counts.tolist(),
        statuses={s: sum(r["status"] == s for r in output.values()) for s in sorted({r["status"] for r in output.values()})})
    if args.split == "development": summary["confusion"] = confusion.tolist()
    write_json(ROOT / "repair" / f"editor_{args.split}_{args.model}_summary.json", summary)
    print(json.dumps(summary), flush=True)


if __name__ == "__main__": main()

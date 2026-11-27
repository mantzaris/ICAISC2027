"""Pinned, independently trained textual-entailment gate, entirely on CUDA."""
import json
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from study.common import ROOT, digest


class Entailment:
    def __init__(self):
        self.manifest = json.loads((ROOT / "followup/nli_manifest.json").read_text())
        path = (ROOT / ".runtime/nli_model_path.txt").read_text().strip()
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True, trust_remote_code=False)
        self.model = AutoModelForSequenceClassification.from_pretrained(path, local_files_only=True,
                        trust_remote_code=False, torch_dtype=torch.float32).to("cuda").eval()
        self.labels = {int(k): v.lower() for k, v in self.model.config.id2label.items()}
        if set(self.labels.values()) != {"entailment", "neutral", "contradiction"}:
            raise ValueError("Unexpected NLI class mapping: " + str(self.labels))
        self.entailment_index = next(k for k, v in self.labels.items() if v == "entailment")

    def score(self, pairs):
        if not pairs: return []
        lengths = [len(self.tokenizer(p[0], p[1], add_special_tokens=True)["input_ids"]) for p in pairs]
        if max(lengths) > 512: raise ValueError("Entailment pair would be truncated")
        batch = self.tokenizer([p[0] for p in pairs], [p[1] for p in pairs], padding=True,
                               truncation=False, return_tensors="pt").to("cuda")
        with torch.inference_mode():
            probabilities = self.model(**batch).logits.double().softmax(-1)
        results = []
        for pair, length, probability in zip(pairs, lengths, probabilities):
            values = {self.labels[i]: float(probability[i]) for i in range(len(probability))}
            results.append(dict(premise=pair[0], hypothesis=pair[1], probabilities=values,
                                accepted=values["entailment"] >= .70, threshold=.70, tokens=length,
                                model=self.manifest["model_id"], revision=self.manifest["revision"],
                                pair_sha256=digest(pair), device="cuda", dtype="float32"))
        return results


def pair(proposal, view):
    from .actors import verification_messages
    record = json.loads(verification_messages(proposal, view)[1]["content"])
    hypothesis = record["candidate_claim"]
    if view["domain"] == "real":
        # The separate generative check judges location and eight-hour scope.
        # NLI checks content support rather than interpreting UTC timestamps.
        hypothesis = {"rain_likely": "Rain is expected.", "rain_unlikely": "Rain is not expected.",
                      "upstream_rising": "The river is forecast to rise.",
                      "downstream_rising": "The river is forecast to rise."}[proposal["predicate"]]
    else:
        # Content support is checked separately from the generative check of
        # exact onset and single/shared scope. Avoid treating NLI as an ontology
        # compiler; those additional fields still need their own checks.
        hypothesis = {
            "nominal": "No exceptional sensor fault or change of process state is reported.",
            "fault_A": "Source A's reading may have the wrong polarity.",
            "fault_B": "Source B's reading may have the wrong polarity.",
            "shared_AB": "Sources A and B may both give readings with the wrong polarity.",
            "world_change": "The actual physical process may change state."}[proposal["predicate"]]
    return [proposal["passage_record"]["text"], hypothesis]


if __name__ == "__main__":
    from .data import synthetic, PREDICATES
    from .engine import Episode
    from .actors import passages
    from study.common import tensor, write_json, now
    examples = {}; worlds = synthetic("development", 4)
    for world in worlds:
        for report in world.reports[:2]:
            key = report["text"]
            if key not in examples: examples[key] = (world, report)
    pairs = []; expected = []; details = []
    for world, report in examples.values():
        view = dict(domain="synthetic")
        span = passages([report])[0]
        for predicate in PREDICATES:
            onset = 99 if predicate == "nominal" else 4
            proposal = dict(predicate=predicate, onset=onset, confidence="moderate", passage_record=span)
            label = report["semantic_label"]
            correct = label is not None and label["predicate"] == predicate and label["onset"] == onset
            pairs.append(pair(proposal, view)); expected.append(correct)
            details.append(dict(report=report["text"], claim=proposal["predicate"], onset=onset, expected=correct))
    model = Entailment(); output = []
    for start in range(0, len(pairs), 32): output.extend(model.score(pairs[start:start + 32]))
    accepted = tensor([r["accepted"] for r in output], dtype=torch.bool); truth = tensor(expected, dtype=torch.bool)
    result = dict(completed_utc=now(), development_only=True, cases=len(pairs), threshold=.70,
                  true_positive=int((accepted & truth).sum()), false_positive=int((accepted & ~truth).sum()),
                  false_negative=int((~accepted & truth).sum()), true_negative=int((~accepted & ~truth).sum()),
                  model=model.manifest,
                  cases_with_decision=[dict(**d, **r) for d, r in zip(details, output)])
    write_json(ROOT / "followup/nli_development_probe.json", result)
    print(json.dumps({k: v for k, v in result.items() if k != "cases_with_decision"}, indent=2))

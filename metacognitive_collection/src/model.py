"""Local frozen autoregressive inference, with saved raw generations and logits."""
import hashlib
import json
import os
import time
from pathlib import Path

import torch

from .config import CAUSES, SOURCES
from .memory import SCHEMA, prompt_messages

AGE_BINS = [0, 1, 3, 6, 10, 20]


class GenerativeModel:
    def __init__(self, root=None, max_tokens=192, max_sequences=32, eager=False):
        from vllm import LLM, SamplingParams
        from vllm.sampling_params import GuidedDecodingParams
        self.root = Path(root or Path(__file__).resolve().parents[1])
        self.manifest = json.loads((self.root / "runtime/model_manifest.json").read_text())
        model_path = (self.root / ".runtime/model_path.txt").read_text().strip()
        self.SamplingParams, self.GuidedDecodingParams = SamplingParams, GuidedDecodingParams
        self.max_tokens = max_tokens
        self.engine = LLM(model=model_path, dtype="bfloat16", max_model_len=4096,
                          max_num_seqs=max_sequences, max_num_batched_tokens=8192,
                          gpu_memory_utilization=0.86, cpu_offload_gb=0, swap_space=0,
                          enforce_eager=eager, enable_prefix_caching=True,
                          structured_outputs_config={"backend": "xgrammar", "disable_any_whitespace": True},
                          trust_remote_code=False, disable_log_stats=True, seed=1729)
        self.tokenizer = self.engine.get_tokenizer()
        self.table = None

    def chat(self, messages):
        return self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                                   enable_thinking=False)

    def generate_beliefs(self, episodes, decode_offset=0):
        prompts = [self.chat(prompt_messages(e)) for e in episodes]
        parameters = [self.SamplingParams(
            temperature=0.7, top_p=0.8, top_k=20, max_tokens=self.max_tokens,
            seed=(e.world.seed * 1009 + e.epoch * 9176 + decode_offset) % (2**31 - 1),
            guided_decoding=self.GuidedDecodingParams(json=SCHEMA)) for e in episodes]
        start_unix = time.time()
        start = time.monotonic()
        outputs = self.engine.generate(prompts, parameters, use_tqdm=False)
        elapsed = time.monotonic() - start
        return [{"text": o.outputs[0].text, "finish_reason": o.outputs[0].finish_reason,
                 "prompt_tokens": len(o.prompt_token_ids), "output_tokens": len(o.outputs[0].token_ids),
                 "prompt_sha256": hashlib.sha256(p.encode()).hexdigest(),
                 "batch_seconds": elapsed, "batch_start_unix": start_unix,
                 "batch_size": len(episodes)} for p, o in zip(prompts, outputs)]

    def likelihood_messages(self, source, state, cause, age, numeric=False):
        descriptions = {
            "nominal": f"The environmental state has been {state} for the last 24 epochs; every source is nominal.",
            "world_change": f"The environment changed from {1-state} to {state} at an unknown time within the past 8 epochs; every source is nominal.",
            "unresolved": f"The current environmental state is {state}; there may be unmodeled source faults or response-lag changes.",
        }
        for s in SOURCES:
            descriptions[f"fault_{s}"] = f"The environmental state has remained {state}. Source {s} became biased toward {1-state} at an unknown time within the last 8 epochs; other sources are nominal."
        task = ("Return a JSON object containing probability, the probability that the sensor reports 1." if numeric
                else "Generate one plausible noisy sensor reading, 0 or 1, under this hypothetical scenario. Return only that single digit.")
        return [{"role": "system", "content":
                 "You simulate synthetic sensors under counterfactual hypotheses, not actual observations. "
                 "Binary label 0 and binary label 1 are possible environmental states and reports. "
                 "For nominal A: P(report=1 | state=0)=0.12 and P(report=1 | state=1)=0.88. "
                 "For nominal B: P(report=1 | state=0)=0.15 and P(report=1 | state=1)=0.85; B responds one epoch late. "
                 "For nominal C: P(report=1 | state=0)=0.05 and P(report=1 | state=1)=0.95. "
                 "For independent nominal D: P(report=1 | state=0)=0.06 and P(report=1 | state=1)=0.94. "
                 "When a source is biased, its tendency reverses. An unknown change time can place an old sample before the change. " + task},
                {"role": "user", "content": f"Hypothesis: {descriptions[cause]} Source: {source}. The sample was acquired {age} epochs before the current time. Account for its response lag and noise. The requested outcome is specifically REPORT=1, not the probability of a correct report."}]

    def build_likelihood_table(self, mode="logits", force=False):
        specs, prompts = [], []
        for age in AGE_BINS:
            for source in SOURCES:
                for state in (0, 1):
                    for cause in CAUSES:
                        specs.append((age, source, state, cause))
                        prompts.append(self.chat(self.likelihood_messages(source, state, cause, age, mode == "numeric")))
        digest = hashlib.sha256((json.dumps(self.manifest, sort_keys=True) + mode + "".join(prompts)).encode()).hexdigest()
        cache_dir = self.root / "runtime" / "likelihoods"
        cache_dir.mkdir(parents=True, exist_ok=True)
        path = cache_dir / f"{mode}_{digest[:16]}.json"
        if path.exists() and not force:
            data = json.loads(path.read_text())
        else:
            if mode == "logits":
                labels = [self.tokenizer.encode(s, add_special_tokens=False) for s in ("0", "1")]
                if any(len(t) != 1 for t in labels):
                    raise RuntimeError("Binary labels must be single tokens")
                ids = [t[0] for t in labels]
                params = self.SamplingParams(temperature=1.0, top_p=1.0, max_tokens=1, logprobs=2,
                                             allowed_token_ids=ids, seed=2718)
            else:
                numeric_schema = {"type": "object", "properties": {"probability": {"type": "number", "minimum": 0, "maximum": 1}},
                                  "required": ["probability"], "additionalProperties": False}
                params = self.SamplingParams(temperature=0.0, max_tokens=32,
                    guided_decoding=self.GuidedDecodingParams(json=numeric_schema), seed=2718)
            start = time.monotonic()
            outputs = self.engine.generate(prompts, params, use_tqdm=False)
            probabilities, raw = [], []
            for spec, output in zip(specs, outputs):
                item = output.outputs[0]
                record = {"condition": spec, "output": item.text}
                if mode == "logits":
                    logprobs = item.logprobs[0]
                    if any(i not in logprobs for i in ids):
                        raise RuntimeError("Both binary logits must be available; refusing silent fallback")
                    logp = torch.tensor([logprobs[i].logprob for i in ids], device="cuda")
                    probability = float(logp.softmax(0)[1].item())
                    record["logprob_0_1"] = logp.tolist()
                else:
                    probability = float(json.loads(item.text)["probability"])
                    if not 0 <= probability <= 1:
                        raise ValueError("Invalid numeric likelihood")
                probabilities.append(probability)
                record["probability_one"] = probability
                raw.append(record)
            data = {"mode": mode, "sha256": digest, "model": self.manifest,
                    "elapsed_seconds": time.monotonic() - start,
                    "probabilities": probabilities, "raw": raw, "age_bins": AGE_BINS}
            path.write_text(json.dumps(data, indent=2) + "\n")
        p = torch.tensor(data["probabilities"], device="cuda").reshape(len(AGE_BINS), 4, 2, 7).clamp(1e-6, 1 - 1e-6)
        self.table = torch.stack((1-p, p), dim=-1)
        self.table_manifest = {"path": str(path.relative_to(self.root)), "sha256": digest, "mode": mode}
        return data

    def likelihoods(self, episode):
        ages = torch.tensor([episode.epoch - episode.world.sample_tick(s, episode.epoch) / episode.config.tick_scale for s in range(4)], device="cuda")
        index = (ages[:, None] - torch.tensor(AGE_BINS, device="cuda")[None, :]).abs().argmin(dim=1)
        return self.table[index, torch.arange(4, device="cuda")]

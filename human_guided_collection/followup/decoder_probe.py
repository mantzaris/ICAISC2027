"""Development-only check of schema visibility versus decoder constraints."""
import json
from study.common import ROOT, now, write_json
from study.model import Generator
from .data import synthetic
from .engine import Episode
from . import actors


if __name__ == "__main__":
    worlds = synthetic("development", 4)
    selected = []; seen = set()
    for world in worlds:
        label = world.reports[1]["semantic_label"]
        key = json.dumps(label, sort_keys=True)
        if key not in seen:
            selected.append(world); seen.add(key)
    views = []
    for world in selected:
        e = Episode(world, "probe"); e.epoch = 4; views.append(e.public_view())
    generator = Generator(max_sequences=32)
    messages = [actors.messages(v) for v in views]
    explicit = [[dict(m) for m in ms] for ms in messages]
    for ms, view in zip(explicit, views):
        ms[0]["content"] += " Output JSON MUST match this schema: " + json.dumps(actors.schema(view), separators=(",", ":"))
    seeds = [actors.seed(w.key, 4) for w in selected]
    original = generator.generate(messages, seeds, schemas=[actors.schema(v) for v in views], max_tokens=384)
    visible = generator.generate(explicit, seeds, schemas=[actors.schema(v) for v in views], max_tokens=384)
    prompts = [generator.tokenizer.apply_chat_template(ms, tokenize=False, add_generation_prompt=True, enable_thinking=False) for ms in explicit]
    free = generator.engine.generate(prompts, [generator.SamplingParams(temperature=.2, top_p=.9, seed=s, max_tokens=384) for s in seeds], use_tqdm=False)
    records = []
    for index, world in enumerate(selected):
        records.append(dict(id=world.key, expected=world.reports[1]["semantic_label"],
                            guided_implicit_schema=original[index]["text"],
                            guided_visible_schema=visible[index]["text"],
                            unconstrained_visible_schema=free[index].outputs[0].text))
    write_json(ROOT / "followup/decoder_diagnostic.json", dict(completed_utc=now(), cases=records, development_only=True))
    print(json.dumps(records, indent=2), flush=True)

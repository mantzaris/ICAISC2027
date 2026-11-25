import json
import time
from pathlib import Path
import torch
from src.model import GenerativeModel
from src.memory import SCHEMA, prompt_messages
from src.simulator import Episode, World
from src.config import Scenario

def main():
    root = Path(__file__).resolve().parents[1]
    model = GenerativeModel(root)
    episodes = [Episode(World(30+i, "stable", Scenario()), "attributed") for i in range(16)]
    prompts = [model.chat(prompt_messages(e)) for e in episodes]
    results=[]
    for name, guide, temperature in [("free_greedy", False, 0), ("json_greedy", True, 0), ("json_sample", True, .7)]:
        params = model.SamplingParams(temperature=temperature, max_tokens=96,
            guided_decoding=model.GuidedDecodingParams(json=SCHEMA) if guide else None)
        start=time.monotonic()
        out=model.engine.generate(prompts, params, use_tqdm=False)
        result={"name":name,"seconds":time.monotonic()-start,"tokens":sum(len(o.outputs[0].token_ids) for o in out),"text":out[0].outputs[0].text}
        results.append(result)
        print(json.dumps(result),flush=True)
        (root/'runtime/profile_inference.json').write_text(json.dumps(results,indent=2)+'\n')
    numeric=model.build_likelihood_table("numeric")
    print(json.dumps({"numeric_seconds":numeric["elapsed_seconds"]}),flush=True)

if __name__=='__main__':
    main()

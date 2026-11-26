import json
import time
import torch
from study.common import ROOT, write_json
from study.model import Generator

if __name__=="__main__":
    start=time.monotonic()
    model=Generator(max_sequences=32)
    messages=[[{"role":"system","content":"Return the requested structured research annotation."},
        {"role":"user","content":"No report is available. Abstain, select -1, confidence .5, empty quote."}]]*8
    outputs=model.generate(messages,list(range(8)))
    write_json(ROOT/"runtime/model_probe.json",{
        "elapsed_seconds":time.monotonic()-start,"gpu":torch.cuda.get_device_name(),
        "memory_allocated":torch.cuda.max_memory_allocated(),"outputs":outputs})
    print(json.dumps({"status":"ok","examples":len(outputs),"first":outputs[0]["text"]}),flush=True)

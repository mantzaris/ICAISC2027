"""Development-only image/API contract check, charged to the bounded pilot."""
import base64
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml

from operator_models.common import evidence_root,require_runpod,write_json
from operator_models.generative import LocalGenerator,parse_record
from operator_models.protocol import project_root

require_runpod()
config=yaml.safe_load((project_root()/"configs/development.yaml").read_text())
config["decoding"]["temperature"]=0.0
root=evidence_root()
fig,ax=plt.subplots(figsize=(4,3),layout="constrained")
ax.bar(["alpha","beta"],[2,5])
ax.set(ylabel="Artificial fixture units",title="DEVELOPMENT API CHECK: NOT STUDY DATA")
for i,v in enumerate([2,5]):
    ax.text(i,v,str(v),ha="center",va="bottom")
path=root/"pilot/vision_fixture.png"
fig.savefig(path,dpi=120)
plt.close(fig)
generator=LocalGenerator("auditor_1","pilot",config)
messages=[dict(role="user",content=[dict(type="text",text='Read this artificial API-check plot. Return only JSON {"higher_bar":"name","alpha":2,"beta":5} with the values actually visible.'),
    dict(type="image_url",image_url=dict(url="data:image/png;base64,"+base64.b64encode(path.read_bytes()).decode()))])]
raw=generator.generate("pilot:vision_contract:v1",messages,config["seed"]+300,128)
result=parse_record(raw["response"]["choices"][0]["message"]["content"]) if raw["http_status"]==200 else None
passed=result==dict(higher_bar="beta",alpha=2,beta=5)
write_json(project_root()/"results/manifests/pilot_vision.json",dict(status="passed" if passed else "failed",response=result,
    http_status=raw["http_status"],call_id=raw["call_id"],test_accessed=False,fixture="explicitly artificial bar chart; not study evidence"))
print(json.dumps(dict(passed=passed,response=result,http_status=raw["http_status"])),flush=True)
if not passed:
    raise RuntimeError("Vision API contract not demonstrated")

"""Supplement figure review with actual captions and executable axis/font facts.

This packaging review preserves the original blind visual review. It cannot
change experimental data, H2 judgments, hypotheses, or statistical decisions.
"""
import base64
import copy
import json
import re

import yaml

from operator_models.common import canonical, digest, evidence_root, file_hash, require_runpod, write_json
from operator_models.generative import LocalGenerator, parse_record
from operator_models.presentation import VISION_RUBRIC
from operator_models.protocol import project_root, require_test

require_runpod()
root=project_root()
config=yaml.safe_load((root/"configs/protocol.yaml").read_text())
require_test(config)
config=copy.deepcopy(config)
config["decoding"]["temperature"]=0.0
generator=LocalGenerator("auditor_1","presentation",config)
manifest=json.loads((root/"results/manifests/figures.json").read_text())
text=(root/"paper/generated_results.tex").read_text()
captions=re.findall(r"\\begin\{figure\}.*?\\caption\{(.*?)\}\\label",text,re.S)
assert len(captions)==4
reviews=[]
for number,caption in enumerate(captions,1):
    path=root/"figures"/f"figure{number}.png"
    geometry=manifest["print_geometry"][str(number)]
    packet=dict(figure=number,caption=caption,
        definitions="A/B denote synthetic queue/regional adapters; NYC denotes historical-arrival adapter A. R/C/D/K/BT/P are numerical rule, conditional model, ordinary distillation, RKD distance, probability tree, proposed model. P syn uses synthetic training trajectories. T is the direct reference. Response error is weighted squared action-probability/delay-CDF difference, dimensionless. Coverage is the fraction of eligible cases producing a valid nonabstaining judged explanation. Record and ledger are explanation conditions. Intervals are unchanged registered percentiles; they can exclude plug-in points.",
        minimum_printed_text_points=geometry["minimum_printed_text_points"],
        axes=[{k:a[k] for k in ("title","xlabel","ylabel","xscale","yscale","xlim","ylim")} for a in geometry["axes"]])
    messages=[dict(role="system",content=VISION_RUBRIC),dict(role="user",content=[
        dict(type="text",text=canonical(packet).decode()),
        dict(type="image_url",image_url=dict(url="data:image/png;base64,"+base64.b64encode(path.read_bytes()).decode()))])]
    raw=generator.generate(f"figure-context:{number}:{file_hash(path)[:16]}:{digest(packet)[:16]}",messages,config["seed"]+number,256)
    try:
        assert raw["http_status"]==200 and raw["response"]["choices"][0]["finish_reason"]=="stop"
        result=parse_record(raw["response"]["choices"][0]["message"]["content"])
        assert result.get("verdict") in ("pass","revise","uncertain") and isinstance(result.get("issues"),list)
        valid=True
    except (AssertionError,KeyError,ValueError,TypeError,IndexError):
        result=dict(verdict="uncertain",issues=["Invalid or truncated context-assisted review; raw record retained."])
        valid=False
    reviews.append(dict(figure=number,sha256=file_hash(path),packet_hash=digest(packet),
                        call_id=raw["call_id"],valid=valid,result=result))
report=dict(role="auditor_1",rubric="Unchanged frozen VISION_RUBRIC",reviews=reviews,
    scope="Supplementary packaging review with actual caption and executable geometry; original visual verdicts and all scientific gates remain retained.")
write_json(root/"results/manifests/figure_review_with_context.json",report)
write_json(evidence_root()/"presentation"/f"figure_context_{digest(report)[:16]}.json",report)
print(json.dumps(report,indent=2),flush=True)

"""Independent generative presentation reviews; never overwrite scientific gates."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import json

from operator_models.common import canonical,digest,file_hash,now,require_runpod,write_json
from operator_models.generative import LocalGenerator,parse_record
from study import PROJECT,paths,require_lock,model_configuration

require_runpod();lock=require_lock();root,results=paths()
parser=argparse.ArgumentParser();parser.add_argument("role",choices=["auditor_1","auditor_2"]);args=parser.parse_args()
contextual=(results/f"presentation_{args.role}.json").exists()
context=dict(scope="Finite frozen simulation inventory; no humans, human learning study, or claim of a new optimization principle.",
    metrics="KL comparisons are signed differences of nonnegative KL values. Numerical trace support and semantic-judge support are separate measurements. Semantic gates apply to semantic comparative claims, not finite counts or interface conformance.",
    sampling="24 synthetic worlds shared across two adapters and 12 October days; six profiles, six operators, three seeds and two replicates. These are simulated combinations, not 12960 calendar episodes observed in 12 days.",
    uncertainty="Whole-world paired intervals for comparisons; finite inventory counts are exact. Development interval-coverage target is 95%, evaluated in four artificial cases with 400 repetitions each; no universal coverage claim.",
    heatmaps="Heatmap axis limits such as (7.5,-0.5) are categorical row coordinates, not negative probabilities. Tick labels give category names; cells give values. Date axes list hash-selected days rather than continuous daily sampling.") if contextual else None
config=model_configuration();config["decoding"]["temperature"]=0
generator=LocalGenerator(args.role,"extension_presentation",config)
rubric=("Review a scientific claim against its supplied numerical evidence. Check sign, scale, denominators, uncertainty, "
        "calibration gates, distinction between observed arrivals and simulated outcomes, and overstatement of novelty or human training benefit. "
        "Do not treat an engineering constraint being enforced as a new learning discovery. A failed semantic gate prevents a semantic superiority claim. "
        "This is a presentation consistency review, not independent certification of the underlying data. "
        "Return only JSON {\"verdict\":\"pass\",\"issues\":[]} with verdict pass, revise, or uncertain; issues are short strings. "
        "A pass must have an empty issues list. Do not include Markdown.")


def assess(packet,kind,image_path=None):
    if contextual:packet={**packet,"study_context":context}
    messages=[dict(role="system",content=rubric)]
    content=canonical(packet).decode()
    if image_path:
        content=[dict(type="text",text=content),dict(type="image_url",image_url=dict(url="data:image/png;base64,"+base64.b64encode(image_path.read_bytes()).decode()))]
    messages.append(dict(role="user",content=content))
    fingerprint=digest([packet,file_hash(image_path) if image_path else None,rubric])[:16]
    raw=generator.generate(f"v2:presentation:{args.role}:{kind}:{packet['id']}:{fingerprint}",messages,
        int(digest(packet["id"])[:8],16),384)
    valid=True
    try:
        choice=raw["response"]["choices"][0]
        if raw["http_status"]!=200 or choice["finish_reason"]!="stop":raise ValueError("HTTP or truncated review")
        result=parse_record(choice["message"]["content"])
        if result.get("verdict") not in ("pass","revise","uncertain") or not isinstance(result.get("issues"),list):raise ValueError("Schema")
        if result["verdict"]=="pass" and result["issues"]:raise ValueError("Contradictory review")
    except (ValueError,KeyError,TypeError,IndexError):
        result=dict(verdict="uncertain",issues=["Invalid or contradictory generated review; raw response retained."]);valid=False
    return dict(id=packet["id"],kind=kind,packet_hash=digest(packet),call_id=raw["call_id"],valid=valid,result=result)


claims=json.loads((results/"manuscript_claims.json").read_text())
with ThreadPoolExecutor(max_workers=4) as pool:reviews=list(pool.map(lambda p:assess(p,"claim"),claims))
if args.role=="auditor_1":
    figures=json.loads((results/"figures.json").read_text())["figures"]
    for key,figure in figures.items():
        packet=dict(id=f"figure{key}",caption=figure["caption"],minimum_printed_text_points=figure["minimum_printed_text_points"],axes=figure["axes"],
            task="Check clipping, overlap, legibility at the stated print size, units, zero/log floors, scope and agreement with the caption. Exact zeros at a labeled floor must not be interpreted as measured nonzero error.")
        reviews.append(assess(packet,"figure",PROJECT/f"figures/extension_v2/figure{key}.png"))
    if (results/"storyboard.json").exists():
        overview=json.loads((results/"storyboard.json").read_text())
        packet=dict(id="application_storyboard",caption=overview["caption"],paper_title=overview["paper_title"],
            bid_title=overview["bid_title"],minimum_printed_text_points=overview["minimum_printed_text_points"],
            inset=overview["inset"],source_ledger_item=overview["source_ledger_item"],selection_rule=overview["case_selection_rule"],
            task="Review the high-level application storyboard for legibility, clipping, overlap, flow and caption consistency. The map and run paths are schematic, not measured timelines or geographic data. Only the clearly labelled recorded nominal trace inset reports measurements. The saved effect is base minus hidden; the displayed change is hidden minus base, converted to percentage points. The three profile cards illustrate configuration choices; the inset is explicitly a separate nominal profile. No performance superiority or human-learning claim is made. Retain disagreement.")
        reviews.append(assess(packet,"figure",PROJECT/"figures/extension_v2/application_storyboard.png"))
report=dict(timestamp=now(),role=args.role,protocol_hash=lock["protocol_hash"],reviews=reviews,contextual_supplement=contextual,
    scope="Independent generative presentation checks, no human adjudication; these do not change scientific outcomes or calibration gates.")
write_json(root/f"presentation_{args.role}_{digest(report)[:16]}.json",report)
label="storyboard_" if (results/"storyboard.json").exists() else ("context_" if contextual else "")
write_json(results/f"presentation_{label}{args.role}.json",report)
print(json.dumps(report,indent=2),flush=True)

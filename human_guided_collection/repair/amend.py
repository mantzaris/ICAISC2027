"""One documented pre-scoring seed-boundary correction; no policy retuning."""
import json
import torch
from study.common import ROOT,now,digest,write_json
from .data import synthetic,native_snapshots,cases
from .actors import public_view
from .develop import aggregate
from .engine import evaluate


def main():
    original=json.loads((ROOT/"repair/amendments/initial_protocol.json").read_text())
    current=json.loads((ROOT/"repair/protocol.json").read_text())
    if current!=original:raise ValueError("Amendment already applied or unexpected protocol")
    scored=list((ROOT/"runs/repair").glob("repair_*/chunk_*.json"))
    if scored:raise ValueError("Expected no numerical evaluation chunks before correction")
    selection=json.loads((ROOT/"repair/selection.json").read_text())
    source=json.loads((ROOT/"runs/repair/editor_development_primary.json").read_text())
    cs=cases(synthetic("development",64)+native_snapshots("development"))
    outputs={c.key:[source[c.key+f":r{t}"]["output"] for t in range(2)] for c in cs}
    confusion=json.loads((ROOT/"repair/editor_development_primary_summary.json").read_text())["confusion"]
    maximum=0.
    for item in selection["grid"]:
        rows=evaluate(cs,outputs,confusion,item["review_cost"],trace=False,
            methods=("sensor_mixture","all_review","selective_value","structural_oracle"))
        summary=aggregate(rows)
        for d,methods in summary.items():
            for method,metrics in methods.items():
                for key,value in metrics.items():maximum=max(maximum,abs(value-item["summary"][d][method][key]))
    if maximum>1e-12:raise ValueError("Development results changed; cannot claim selection invariance")
    input_checks=0
    for split,count in (("development",64),("evaluation",original["synthetic_evaluation_contexts"])):
        cs=cases(synthetic(split,count)+native_snapshots(split))
        for model in ("primary","secondary"):
            records=json.loads((ROOT/"runs/repair"/f"editor_{split}_{model}.json").read_text())
            if len(records)!=2*len(cs):raise ValueError("Wait for complete editor generation")
            for c in cs:
                for topic in range(2):
                    if records[c.key+f":r{topic}"]["view"]!=public_view(c,topic):raise ValueError("Editor input mismatch")
                    input_checks+=1
    old_cache=ROOT/"data/processed"/f"repair_evaluation_{original['source_hashes']['repair/data.py'][:12]}.pt"
    old=torch.load(old_cache,map_location="cuda",weights_only=False);new=native_snapshots("evaluation")
    if len(old)!=len(new):raise ValueError("Native cohort changed")
    for a,b in zip(old,new):
        for name in ("key","group","split","domain","truth","context","start_time"):
            if getattr(a,name)!=getattr(b,name):raise ValueError("Native metadata changed")
        for name in ("base","values"):
            if not torch.equal(getattr(a,name),getattr(b,name)):raise ValueError("Native observations changed")
    units=json.loads((ROOT/"repair/unit_checks.json").read_text())
    if not units["passed"] or units["tests"]!=10:raise ValueError("New boundary regression test must pass")
    amendment=dict(applied_utc=now(),original_protocol_sha256=digest(original),
        reason="cases() previously seeded notices by position in a possibly concatenated snapshot list. Generation built the domains separately while the runner combined them. Use a per-domain context counter so all construction routes produce the same notices.",
        timing="Caught during editor generation, before any held-out numerical rollout or score existed. No policy/comparison/sample-size/selection change.",
        evaluation_chunks_before_correction=0,development_grid_maximum_change=maximum,
        reconstructed_editor_inputs=input_checks,native_unchanged_snapshots=len(new),
        preserved_initial_files=["initial_protocol.json","initial_data.py.txt","initial_test_repair.py.txt","initial_unit_checks.json"],
        changed_scientific_files=["repair/data.py","repair/test_repair.py"],
        selection_sha256=digest((ROOT/"repair/selection.json").read_bytes()))
    write_json(ROOT/"repair/amendments/pre_scoring_seed_boundary.json",amendment)
    for name in amendment["changed_scientific_files"]:current["source_hashes"][name]=digest((ROOT/name).read_bytes())
    current["source_hashes"]["repair/amend.py"]=digest((ROOT/"repair/amend.py").read_bytes())
    current["resource_hashes"]["repair/unit_checks.json"]=digest((ROOT/"repair/unit_checks.json").read_bytes())
    current["resource_hashes"]["repair/amendments/pre_scoring_seed_boundary.json"]=digest((ROOT/"repair/amendments/pre_scoring_seed_boundary.json").read_bytes())
    current["amendment"]=dict(applied_utc=amendment["applied_utc"],parent_protocol_sha256=digest(original),
        record="repair/amendments/pre_scoring_seed_boundary.json",type="pre_scoring_implementation_correction")
    write_json(ROOT/"repair/protocol.json",current)
    print(json.dumps(dict(**amendment,amended_protocol_sha256=digest(current))),flush=True)


if __name__=="__main__":main()

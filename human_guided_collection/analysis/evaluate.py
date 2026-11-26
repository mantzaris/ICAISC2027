"""Frozen primary analysis; emits compact evidence, not manuscript conclusions by hand."""
import json
from pathlib import Path
import torch
from study.common import ROOT,tensor,write_json,now,digest
from analysis.statistics import paired,cluster_interval,classify,randomization_p,holm

def read(tag):
    folder=ROOT/"runs"/tag
    if not (folder/"complete.json").exists():raise RuntimeError("Run is incomplete: "+tag)
    return json.loads((folder/"summary.json").read_text())

def primary(protocol):
    for name,expected in protocol["analysis_hashes"].items():
        if digest((ROOT/name).read_bytes())!=expected:raise RuntimeError("Frozen analysis changed: "+name)
    runs={domain:read(tag) for domain,tag in protocol["primary_runs"].items()}
    comparator=protocol["comparators"]
    claims={}
    for domain,condition in (("synthetic","useful"),("real",None)):
        result=paired(runs[domain],"full",comparator[domain],condition=condition)
        result.update(threshold=-.02,status=classify(result,-.02),domain=domain)
        claims["H1_"+domain]=result
    result=paired(runs["synthetic"],"full","eig",condition="misleading")
    result.update(threshold=-.01,status=classify(result,-.01),domain="synthetic")
    claims["H2_equation"]=result
    for name,filters in (("G1_irrelevant",{"condition":"irrelevant"}),
                         ("G1_misleading",{"condition":"misleading"}),
                         ("G1_genuine_change",{"regime":"change"})):
        result=paired(runs["synthetic"],"full",comparator["synthetic"],**filters)
        result.update(threshold=.02,status=classify(result,.02),domain="synthetic")
        claims[name]=result
    tables={};secondary=[];pvalues=[]
    for domain,rows in runs.items():
        tables[domain]={}
        for condition in sorted({r["condition"] for r in rows})+["all"]:
            selected=[r for r in rows if condition=="all" or r["condition"]==condition]
            tables[domain][condition]={}
            for method in sorted({r["method"] for r in rows}):
                cases=[r for r in selected if r["method"]==method]
                result=cluster_interval([r["brier"] for r in cases],[r["group"] for r in cases])
                result.update(positive=sum(r["truth"] for r in cases),
                    spent_mean=tensor([r["spent"] for r in cases]).mean(0).tolist(),
                    actions_mean=float(tensor([r["actions"] for r in cases]).mean()),
                    annotations=sum(r["annotations"] for r in cases),invalid=sum(r["invalid"] for r in cases),
                    reviews=sum(r["reviews"] for r in cases),
                    output_tokens=sum(r["output_tokens"] for r in cases),
                    fresh_output_tokens=sum(r.get("fresh_output_tokens",r["output_tokens"]) for r in cases),
                    cached_reviews=sum(r.get("cached_reviews",0) for r in cases))
                tables[domain][condition][method]=result
        full={r["id"]:r for r in rows if r["method"]=="full"}
        for method in sorted({r["method"] for r in rows}-{ "full" }):
            other={r["id"]:r for r in rows if r["method"]==method}
            ids=sorted(full)
            result=paired(rows,"full",method)
            p=randomization_p([full[k]["brier"]-other[k]["brier"] for k in ids],
                              [full[k]["group"] for k in ids])
            result.update(domain=domain,p_one_sided=p)
            secondary.append(result);pvalues.append(p)
    for result,p in zip(secondary,holm(pvalues)):result["p_holm"]=p
    sensitivity=paired(runs["real"],"full",comparator["real"],block28=True)
    sensitivity.update(threshold=-.02,status=classify(sensitivity,-.02))
    result={"analyzed_utc":now(),"protocol_sha256":digest(protocol),"claims":claims,
            "H1_conjunction_supported":all(claims[k]["status"]=="supported" for k in ("H1_synthetic","H1_real")),
            "protection_conjunction_supported":all(claims[k]["status"]=="supported" for k in claims if k.startswith("G1")),
            "tables":tables,"secondary_comparisons":secondary,"native_28_day_sensitivity":sensitivity}
    write_json(ROOT/"results/primary_analysis.json",result)
    print(json.dumps({"claims":claims,"native_28_day_sensitivity":sensitivity},indent=2))
    return result

if __name__=="__main__":primary(json.loads((ROOT/"protocol.json").read_text()))

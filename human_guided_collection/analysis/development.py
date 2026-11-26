import argparse
from collections import Counter
import gzip
import json
import torch
from study.common import ROOT, tensor, write_json

def summarize(tag):
    if not tag.startswith("development"):
        raise ValueError("This diagnostic is restricted to development runs")
    folder=ROOT/"runs"/tag
    if not (folder/"complete.json").exists():
        raise ValueError("Wait for a complete run before development selection")
    rows=json.loads((folder/"summary.json").read_text())
    results={}
    for condition in ["all","useful","irrelevant","misleading","native"]:
        subset=[r for r in rows if condition=="all" or r["condition"]==condition]
        if not subset: continue
        results[condition]={}
        for method in sorted({r["method"] for r in subset}):
            cases=[r for r in subset if r["method"]==method]
            x=tensor([r["brier"] for r in cases])
            results[condition][method]={
                "mean_brier":float(x.mean()),"n":len(cases),
                "invalid":sum(r["invalid"] for r in cases),
                "reviews":sum(r["reviews"] for r in cases),
                "accepted_annotations":sum(r["annotations"] for r in cases)}
    invalid=Counter();examples=[]
    for path in sorted(folder.glob("*.json.gz")):
        with gzip.open(path,"rt") as stream: record=json.load(stream)
        for row in record["records"]:
            event=row["intervention"]
            if not event: continue
            invalid[event["reason"]]+=1
            if len(examples)<8 and event["proposal"]:
                examples.append({"method":record["summary"]["method"],"epoch":row["epoch"],"event":event})
    output={"tag":tag,"means":results,"intervention_outcomes":dict(invalid),"examples":examples}
    write_json(ROOT/"results"/(tag+".json"),output)
    print(json.dumps(output,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("tag");summarize(p.parse_args().tag)

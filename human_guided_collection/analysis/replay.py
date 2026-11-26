"""Reconstruct numerical decisions and actor messages from recorded generations."""
import argparse
import gzip
import json
from pathlib import Path
import torch
from study.common import ROOT,tensor,digest,write_json,now
from study.synthetic import World,nominal_table,catalog
from study.engine import Episode,Options
from study.model import actor_messages,actor_schema
from study.run import needs_review,role_for

def replay(tag,limit=0):
    paths=sorted((ROOT/"runs"/tag).glob("*.json.gz"))
    if limit: paths=paths[:limit]
    likelihood=json.loads((ROOT/"runtime/generated_likelihoods.json").read_text())["probabilities"]
    synthetic=tensor(likelihood)
    config=json.loads((ROOT/"runs"/tag/"configuration.json").read_text())["args"]
    if config.get("analytical_likelihoods"):synthetic=nominal_table(catalog())
    real_bundle=None
    counts={"episodes":0,"decisions":0,"actions_matched":0,"messages_matched":0,
            "knowledge_matched":0,"max_numeric_error":0.,"constraint_violations":0}
    failures=[]
    for index,path in enumerate(paths):
        with gzip.open(path,"rt") as stream: data=json.load(stream)
        raw=data["world"]; summary=data["summary"]
        world=World(raw["key"],raw["split"],raw["group"],raw["regime"],raw["condition"],
                    tensor(raw["values"],dtype=torch.long),raw["truth"],raw["reports"],
                    raw["initial_probability"],raw["domain"],raw["start_time"],tuple(raw["source_names"]))
        world.oracle_predicate=raw.get("oracle_predicate","")
        if world.domain=="real":
            if real_bundle is None:
                from study.real import prepare
                real_bundle=prepare()
            entry=real_bundle[world.regime]
            world.calibration_labels=entry["labels"];table=entry["likelihood"]
        else: table=synthetic
        episode=Episode(world,summary["method"],table,Options(**data["options"]))
        generations=iter(data["generations"])
        for expected in data["records"]:
            episode.receive();generation=None
            if needs_review(episode):
                generation=next(generations)
                view,_=episode.public_view(episode.state())
                if episode.method in ("rules","oracle"):
                    from study.rules import messages as rule_messages
                    messages=rule_messages(view)
                else:messages=actor_messages(view,role_for(episode.method))
                if "schema_sha256" in generation and digest(actor_schema(view,role_for(episode.method)))!=generation["schema_sha256"]:
                    failures.append([path.name,episode.epoch,"action_schema"])
                if digest(messages)==digest(generation["messages"]):
                    counts["messages_matched"]+=1
                else: failures.append([path.name,episode.epoch,"messages"])
            observed=episode.step(generation)
            counts["decisions"]+=1
            if observed["action"]==expected["action"]:counts["actions_matched"]+=1
            else:failures.append([path.name,expected["epoch"],"action"])
            if digest(observed["knowledge"])==digest(expected["knowledge"]):counts["knowledge_matched"]+=1
            else:failures.append([path.name,expected["epoch"],"knowledge"])
            for key in expected["numeric"]:
                actual=tensor(observed["numeric"][key]);saved=tensor(expected["numeric"][key])
                if actual.numel():
                    error=float((actual-saved).abs().max())
                    counts["max_numeric_error"]=max(counts["max_numeric_error"],error)
            if min(observed["budget_after"])<0:counts["constraint_violations"]+=1
        counts["episodes"]+=1
        if (index+1)%100==0:print(json.dumps(counts),flush=True)
    result={"tag":tag,"checked_utc":now(),**counts,"failures":failures,
            "pass":not failures and counts["max_numeric_error"]<=1e-5 and counts["constraint_violations"]==0}
    write_json(ROOT/"results"/(tag+"_replay.json"),result)
    print(json.dumps(result,indent=2))
    if not result["pass"]:raise SystemExit(1)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("tag");p.add_argument("--limit",type=int,default=0)
    a=p.parse_args();replay(a.tag,a.limit)

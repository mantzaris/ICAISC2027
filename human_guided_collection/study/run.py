"""Checkpointed paired rollouts; evaluation requires an explicit frozen protocol."""
import argparse
from dataclasses import asdict, replace
import gzip
import json
import time
from pathlib import Path
import copy
import torch
from .common import ROOT, now, digest, check_deadline, write_json
from .engine import Episode, Options, METHODS
from .model import Generator, actor_messages, actor_schema
from .synthetic import make_worlds, catalog, nominal_table

def source_hashes():
    return {str(p.relative_to(ROOT)):digest(p.read_bytes())
            for folder in ("study","tests")
            for p in sorted((ROOT/folder).glob("*.py"))}

def resource_hashes():
    names=("runtime/model_manifest.json","runtime/model_manifest_secondary.json",
           "runtime/generated_likelihoods.json","runtime/data_manifest.json",
           "data/processed/real_v3.pt")
    return {name:digest((ROOT/name).read_bytes()) for name in names}

def role_for(method):
    return {"automatic":"automatic","agentic":"agentic","list":"list"}.get(method,"full")

def needs_review(episode):
    return (episode.method!="autonomous" and episode.epoch in (0,3,6,9)
            and (episode.method!="premission" or episode.epoch==0))

def generation_seed(world_key,epoch,offset=0):
    # Same episode/decision seed across methods; IDs never appear in prompts.
    return (int(digest(world_key)[:8],16)+epoch*9176+offset)%(2**31-1)

def save_episode(path,episode,wall):
    summary=episode.result()
    record={"summary":summary,"options":asdict(episode.options),"world":{
        "key":episode.world.key,"split":episode.world.split,"group":episode.world.group,
        "domain":episode.world.domain,"regime":episode.world.regime,"condition":episode.world.condition,
        "truth":episode.world.truth,"values":episode.world.values.tolist(),
        "reports":episode.world.reports,"source_names":episode.world.source_names,
        "start_time":episode.world.start_time,"initial_probability":episode.world.initial_probability,
        "oracle_predicate":episode.world.oracle_predicate},
        "records":episode.records,"generations":episode.generations,"wall_seconds_per_batch":wall}
    temporary=path.with_suffix(".partial")
    with gzip.open(temporary,"wt",encoding="utf-8") as stream: json.dump(record,stream,allow_nan=False)
    temporary.replace(path)
    return summary

def run(args):
    check_deadline()
    if args.split=="evaluation":
        protocol=json.loads((ROOT/"protocol.json").read_text())
        if protocol["source_hashes"]!=source_hashes():
            raise RuntimeError("Scientific source changed after protocol freeze")
        if protocol["resource_hashes"]!=resource_hashes():
            raise RuntimeError("Frozen model/data/likelihood resource changed")
        if protocol["registered_runs"].get(args.tag)!=vars(args):
            raise RuntimeError("Evaluation configuration is not in the frozen run registry")
    else: protocol=None
    directory=ROOT/"runs"/args.tag
    directory.mkdir(parents=True,exist_ok=True)
    methods=args.methods.split(",")
    if any(m not in METHODS for m in methods): raise ValueError("Unregistered method")
    if args.domain=="synthetic":
        worlds=make_worlds(args.split,args.per_regime,stress=args.stress)
    else:
        from .real import worlds as real_worlds
        worlds=real_worlds(args.split)
        if args.limit_worlds: worlds=worlds[:args.limit_worlds]
        if args.stress=="report_delay":
            for world in worlds:
                world.reports=copy.deepcopy(world.reports)
                for report in world.reports:report["arrival"]+=4
    plan={"args":vars(args),"started_utc":now(),"source_hashes":source_hashes(),
          "world_ids":[w.key for w in worlds],"methods":methods}
    config_path=directory/"configuration.json"
    if config_path.exists():
        previous=json.loads(config_path.read_text())
        if previous["args"]!=plan["args"] or previous["source_hashes"]!=plan["source_hashes"]:
            raise RuntimeError("Refusing to mix changed configuration with existing run")
    else: write_json(config_path,plan)
    pending=[];summaries=[]
    for world in worlds:
        for method in methods:
            filename=digest([world.key,method])[:24]+".json.gz"
            path=directory/filename
            if path.exists():
                with gzip.open(path,"rt") as stream: summaries.append(json.load(stream)["summary"])
            else: pending.append((world,method,path))
    if not pending:
        print("COMPLETE cached",len(summaries),flush=True);return
    model=(Generator(max_sequences=args.batch,label=args.model_label)
           if any(m not in ("autonomous","rules","oracle") for m in methods) else None)
    if args.domain=="synthetic" and args.analytical_likelihoods:
        synthetic_table=nominal_table(catalog())
    elif args.domain=="synthetic" and (ROOT/"runtime/generated_likelihoods.json").exists():
        synthetic_table=torch.tensor(json.loads((ROOT/"runtime/generated_likelihoods.json").read_text())["probabilities"],
                                     device="cuda",dtype=torch.float64)
    else:
        synthetic_table=model.likelihood_table(catalog()) if args.domain=="synthetic" else None
    for start in range(0,len(pending),args.batch):
        check_deadline()
        specs=pending[start:start+args.batch]
        episodes=[]
        for world,method,path in specs:
            options=Options(coefficient=args.coefficient,cap=args.cap,
                adaptive_reliability=not args.constant_reliability,
                expiry=not args.no_expiry,provenance_grouping=not args.no_grouping,
                fixed_window=args.fixed_window)
            if args.domain=="real":
                options=replace(options,budget=(5.,4.,1.),periods=(1,1,4,1))
            if args.stress=="tight_budget":
                options=replace(options,budget=tuple(v*.5 for v in options.budget))
            if args.stress=="source_denial":
                options=replace(options,allowed_sources=(True,True,True,False))
            table=synthetic_table if args.domain=="synthetic" else world.likelihood
            episodes.append(Episode(world,method,table,options))
        started=time.monotonic()
        for epoch in range(12):
            requests=[];indices=[];seeds=[];selected={};schemas=[]
            for i,episode in enumerate(episodes):
                episode.receive()
                if needs_review(episode):
                    view,_=episode.public_view(episode.state())
                    if episode.method in ("rules","oracle"):
                        from .rules import propose,oracle
                        selected[i]=(propose(view) if episode.method=="rules" else
                                     oracle(view,episode.world.oracle_predicate))
                        continue
                    requests.append(actor_messages(view,role_for(episode.method)))
                    schemas.append(actor_schema(view,role_for(episode.method)))
                    indices.append(i);seeds.append(generation_seed(episode.world.key,epoch,args.decode_offset))
            outputs=model.generate(requests,seeds,schemas=schemas) if requests else []
            selected.update(zip(indices,outputs))
            for i,episode in enumerate(episodes):
                episode.step(selected.get(i))
        elapsed=time.monotonic()-started
        for (_,_,path),episode in zip(specs,episodes):
            summaries.append(save_episode(path,episode,elapsed))
        write_json(directory/"summary.json",summaries)
        checkpoint={"updated_utc":now(),"completed":len(summaries),
                    "total":len(worlds)*len(methods),"last_batch_seconds":elapsed,
                    "generation_calls":model.calls if model else 0,"generated_tokens":model.tokens if model else 0,
                    "fresh_generation_calls":model.fresh_calls if model else 0,
                    "fresh_generated_tokens":model.fresh_tokens if model else 0,
                    "cuda_peak_allocated":torch.cuda.max_memory_allocated()}
        write_json(directory/"checkpoint.json",checkpoint)
        print(json.dumps(checkpoint),flush=True)
    write_json(directory/"complete.json",{"completed_utc":now(),"episodes":len(summaries),
                                          "source_hashes":source_hashes()})
    print("COMPLETE",args.tag,len(summaries),flush=True)

def parser():
    parser=argparse.ArgumentParser()
    parser.add_argument("--tag",required=True)
    parser.add_argument("--split",choices=["development","evaluation"],default="development")
    parser.add_argument("--domain",choices=["synthetic","real"],default="synthetic")
    parser.add_argument("--methods",default=",".join(m for m in METHODS if m!="oracle"))
    parser.add_argument("--per-regime",type=int,default=4)
    parser.add_argument("--limit-worlds",type=int,default=0)
    parser.add_argument("--batch",type=int,default=64)
    parser.add_argument("--coefficient",type=float,default=.5)
    parser.add_argument("--cap",type=float,default=2.)
    parser.add_argument("--constant-reliability",action="store_true")
    parser.add_argument("--no-expiry",action="store_true")
    parser.add_argument("--no-grouping",action="store_true")
    parser.add_argument("--fixed-window",action="store_true")
    parser.add_argument("--decode-offset",type=int,default=0)
    parser.add_argument("--model-label",choices=["primary","secondary"],default="primary")
    parser.add_argument("--analytical-likelihoods",action="store_true")
    parser.add_argument("--stress",choices=["none","tight_budget","source_denial","unmodeled_onset","report_delay"],default="none")
    return parser

if __name__=="__main__":
    run(parser().parse_args())

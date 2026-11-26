"""Checkpointed paired rollouts; evaluation requires an explicit frozen protocol."""
import argparse
from dataclasses import asdict, replace
import gzip
import json
import time
from pathlib import Path
import torch
from .common import ROOT, now, digest, check_deadline, write_json
from .engine import Episode, Options, METHODS
from .model import Generator, actor_messages
from .synthetic import make_worlds, catalog

def source_hashes():
    return {str(p.relative_to(ROOT)):digest(p.read_bytes())
            for folder in ("study","tests")
            for p in sorted((ROOT/folder).glob("*.py"))}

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
        "start_time":episode.world.start_time,"initial_probability":episode.world.initial_probability},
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
    else: protocol=None
    directory=ROOT/"runs"/args.tag
    directory.mkdir(parents=True,exist_ok=True)
    methods=args.methods.split(",")
    if any(m not in METHODS for m in methods): raise ValueError("Unregistered method")
    if args.domain=="synthetic":
        worlds=make_worlds(args.split,args.per_regime)
    else:
        from .real import worlds as real_worlds
        worlds=real_worlds(args.split)
        if args.limit_worlds: worlds=worlds[:args.limit_worlds]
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
    model=Generator(max_sequences=args.batch)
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
            table=synthetic_table if args.domain=="synthetic" else world.likelihood
            episodes.append(Episode(world,method,table,options))
        started=time.monotonic()
        for epoch in range(12):
            requests=[];indices=[];seeds=[]
            for i,episode in enumerate(episodes):
                episode.receive()
                if needs_review(episode):
                    view,_=episode.public_view(episode.state())
                    requests.append(actor_messages(view,role_for(episode.method)))
                    indices.append(i);seeds.append(generation_seed(episode.world.key,epoch,args.decode_offset))
            outputs=model.generate(requests,seeds) if requests else []
            selected=dict(zip(indices,outputs))
            for i,episode in enumerate(episodes):
                episode.step(selected.get(i))
        elapsed=time.monotonic()-started
        for (_,_,path),episode in zip(specs,episodes):
            summaries.append(save_episode(path,episode,elapsed))
        write_json(directory/"summary.json",summaries)
        checkpoint={"updated_utc":now(),"completed":len(summaries),
                    "total":len(worlds)*len(methods),"last_batch_seconds":elapsed,
                    "generation_calls":model.calls,"generated_tokens":model.tokens,
                    "cuda_peak_allocated":torch.cuda.max_memory_allocated()}
        write_json(directory/"checkpoint.json",checkpoint)
        print(json.dumps(checkpoint),flush=True)
    write_json(directory/"complete.json",{"completed_utc":now(),"episodes":len(summaries),
                                          "source_hashes":source_hashes()})
    print("COMPLETE",args.tag,len(summaries),flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--tag",required=True)
    parser.add_argument("--split",choices=["development","evaluation"],default="development")
    parser.add_argument("--domain",choices=["synthetic","real"],default="synthetic")
    parser.add_argument("--methods",default=",".join(METHODS))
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
    run(parser.parse_args())

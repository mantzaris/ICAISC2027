"""Local human workbench backed by the same CUDA episode controller.

Bind only to loopback; reach the Pod through an SSH local tunnel. This demo
uses development worlds and never writes into scientific experiment runs.
"""
import argparse
import copy
import json
import mimetypes
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from urllib.parse import urlparse
from study.common import ROOT,tensor,write_json,now
from study.engine import Episode,Options
from study.synthetic import make_worlds,catalog,nominal_table

DIST=Path(__file__).resolve().parent/"dist"

class Workbench:
    def __init__(self):
        self.native_worlds=None
        self.reset()

    def scenarios(self):
        if self.native_worlds is None:
            from study.real import worlds
            self.native_worlds=worlds("development")
        return [{"id":w.key,"label":w.regime.title()+" · "+w.start_time[:10]}
                for w in self.native_worlds]

    def reset(self,regime="shared_fault",condition="useful",domain="synthetic",native_id=None):
        protocol=ROOT/"protocol.json"
        coefficient=json.loads(protocol.read_text())["coefficient"] if protocol.exists() else .5
        if domain=="real":
            self.scenarios()
            eligible=[w for w in self.native_worlds if native_id is None or w.key==native_id]
            if not eligible:raise ValueError("Unknown native development scenario")
            world=eligible[0];table=world.likelihood
            options=Options(coefficient=coefficient,budget=(5.,4.,1.),periods=(1,1,4,1))
        elif domain=="synthetic":
            worlds=make_worlds("development",per_regime=2,conditions=(condition,))
            eligible=[w for w in worlds if w.regime==regime]
            if not eligible:raise ValueError("Unknown synthetic development scenario")
            world=eligible[0];table=nominal_table(catalog())
            options=Options(coefficient=coefficient)
        else:raise ValueError("Unknown scenario domain")
        self.episode=Episode(world,"full",table,options)
        self.episode.receive();self.staged=None;self.preview_result=None
        self.events=[]

    def state(self):
        base=self.episode
        preview=copy.deepcopy(base)
        preview.epoch=min(preview.epoch,11)
        if self.staged:preview.apply_generation(self.staged)
        info=preview.state();view,graph=preview.public_view(info)
        unedited=copy.deepcopy(base);unedited.epoch=min(unedited.epoch,11)
        before=unedited.state()
        for option in view["options"]:
            i=option["id"]
            option["before_score"]=float(before["score"][i])
            why=[]
            if not option["feasible"]:
                if any(c>b+1e-9 for c,b in zip(option["cost"],base.budget.tolist())):why.append("resource budget exceeded")
                if option["arrival"]>=base.options.horizon:why.append("arrives after the decision deadline")
                if (i,option["acquired"]) in base.requested:why.append("this packet was already requested")
                elif base.world.domain=="real" and any(source==i for source,_ in base.requested):
                    why.append("this source was already acquired in this episode")
            elif not option["pareto"]:why.append("dominated by another feasible option")
            elif i!=info["action"]:why.append("lower score under the declared resource preference")
            else:why.append("highest preference score on the feasible frontier")
            option["why"]=why
        view.update(graph=graph,recommended=info["action"],staged=self.preview_result,
                    epoch=base.epoch,
                    finished=base.epoch>=base.options.horizon,
                    pending=[{k:p[k] for k in ("source","acquired","arrival")} for p in base.pending],
                    ledger=[{k:r[k] for k in ("epoch","action","human_override","budget_after","intervention")} for r in base.records],
                    mode="Live CUDA · "+("native 2023" if base.world.domain=="real" else "synthetic development"),
                    scenario_id=base.world.key,
                    scenario_description=(base.world.regime.title()+" · "+base.world.start_time[:10]+
                        " · Predict downstream high flow at 17:45 UTC" if base.world.domain=="real" else
                        "Synthetic development · Predict the final binary process state"),
                    score_weight=base.options.coefficient,events=self.events[-5:])
        return view

    def annotate(self,proposal):
        if self.episode.epoch>=12:raise ValueError("Episode finished; start a new scenario")
        report=next((r for r in self.episode.world.available_reports(self.episode.epoch)
                     if r["id"]==proposal.get("report_id")),None)
        if (report and proposal.get("predicate")!="abstain" and self.episode.options.expiry
                and report["expires"]<=self.episode.epoch):
            raise ValueError("This report has expired; it cannot support a new active annotation")
        record={"text":json.dumps(proposal),"finish_reason":"stop","messages":[],
                "output_tokens":0,"prompt_tokens":0,"seed":None,"origin":"human_interface"}
        preview=copy.deepcopy(self.episode)
        outcome=preview.apply_generation(record)
        if not outcome["accepted"] and outcome["reason"] not in ("abstained","no_change"):
            raise ValueError(outcome["reason"])
        self.staged=record;self.preview_result=outcome
        self.events.append("Annotation staged. The collection table shows its preview.")

    def step(self,choice=None):
        if self.episode.epoch>=12:raise ValueError("Episode finished; start a new scenario")
        # Check an override against a disposable preview before mutating the live episode.
        preview=copy.deepcopy(self.episode)
        preview.step(self.staged,override=choice)
        result=self.episode.step(self.staged,override=choice)
        self.staged=None;self.preview_result=None
        self.events.append("Step "+str(result["epoch"])+": "+("wait" if result["action"]<0 else "requested "+"ABCD"[result["action"]]))
        if self.episode.epoch<12:self.episode.receive()
        write_json(ROOT/".runtime/interface_session.json",{"updated_utc":now(),"development_demo":True,
                   "records":self.episode.records,"generations":self.episode.generations})

class Handler(BaseHTTPRequestHandler):
    def json_response(self,data,status=200):
        payload=json.dumps(data,allow_nan=False).encode()
        self.send_response(status);self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(payload)));self.end_headers();self.wfile.write(payload)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/api/state":
            self.json_response(self.server.workbench.state());return
        if path=="/api/scenarios":
            self.json_response(self.server.workbench.scenarios());return
        file=(DIST/("index.html" if path=="/" else path.lstrip("/"))).resolve()
        if DIST.resolve() not in file.parents or not file.is_file():self.send_error(404);return
        data=file.read_bytes();self.send_response(200)
        self.send_header("Content-Type",mimetypes.guess_type(str(file))[0] or "application/octet-stream")
        self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
    def do_POST(self):
        try:
            # Browser mutations must be same-origin; the service stays behind a local tunnel.
            origin=self.headers.get("Origin")
            if origin and urlparse(origin).netloc!=self.headers.get("Host"):
                raise ValueError("Cross-origin mutation is not permitted")
            size=int(self.headers.get("Content-Length","0"))
            if size>16384:raise ValueError("Request too large")
            payload=json.loads(self.rfile.read(size) or b"{}")
            workbench=self.server.workbench
            if self.path=="/api/annotate":workbench.annotate(payload)
            elif self.path=="/api/step":workbench.step(payload.get("choice"))
            elif self.path=="/api/discard":workbench.staged=None;workbench.preview_result=None
            elif self.path=="/api/reset":workbench.reset(payload.get("regime","shared_fault"),payload.get("condition","useful"),
                                                         payload.get("domain","synthetic"),payload.get("native_id"))
            else:self.send_error(404);return
            self.json_response(workbench.state())
        except (ValueError,KeyError,TypeError) as exc:self.json_response({"error":str(exc)},400)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8777)
    p.add_argument("--followup",action="store_true",help="Use the IPV follow-up development controller")
    a=p.parse_args()
    if a.followup:
        from followup.workbench import Workbench
    server=HTTPServer(("127.0.0.1",a.port),Handler);server.workbench=Workbench()
    print(f"Collection workbench: http://127.0.0.1:{a.port}",flush=True)
    server.serve_forever()

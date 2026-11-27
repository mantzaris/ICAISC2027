"""Human-operated development demo; human annotations stay out of experiment runs."""
import copy
import json
from study.common import ROOT, digest, now, write_json
from .data import synthetic, native_snapshots, cases
from .numerics import tables, solve, grids, state_index, condition_trace
from .actors import OPERATIONS, public_view
from .network import build

LABELS=("Collect A","Collect B","Collect C","Collect D","Review lineage","Review polarity")


class Workbench:
    def __init__(self):
        self.development={};self.reset()

    def reset(self,domain="synthetic",index=0):
        if domain not in ("synthetic","semi_native"):raise ValueError("Choose a development domain")
        if domain not in self.development:
            self.development[domain]=synthetic("development",64) if domain=="synthetic" else native_snapshots("development")
        worlds=self.development[domain]
        if not isinstance(index,int) or not 0<=index<len(worlds):raise ValueError("Unknown development context")
        # Fixed composition for the demonstration, never chosen by predictive loss.
        self.case=cases(worlds)[index*4+1];self.domain=domain;self.index=index
        self.selection=json.loads((ROOT/"repair/selection.json").read_text())
        confusion=json.loads((ROOT/"repair/editor_development_primary_summary.json").read_text())["confusion"]
        self.table=tables(self.case.snapshot.base,confusion);self.policy=solve(self.table,self.selection["review_cost"])
        self.values=[0]*6;self.pending=None;self.staged=None;self.ledger=[];self.finished=False

    def options(self,values):
        i=state_index(values);g=grids();cost=self.selection["review_cost"]
        q=(self.table["branches"][0,i]*self.policy["value"][0,g["children"][i]]).sum(-1)
        best=int(self.policy["action"][0,i]);options=[]
        for a in range(6):
            feasible=bool(g["available"][i,a]) and not self.finished
            loss=float(q[a])+(cost if a>=4 else 0.)
            why=("Already acquired/reviewed" if values[a] else "Collection budget exhausted" if a<4 and sum(v!=0 for v in values[:4])>=3
                 else "Decision deadline reached" if sum(v!=0 for v in values)>=4 or self.finished else
                 "Lowest expected continuation loss" if a==best else
                 "Equivalent loss at numerical precision" if abs(loss-float(self.policy["value"][0,i]))<1e-10 else
                 "Higher expected loss than the recommended action")
            options.append(dict(id=a,label=LABELS[a],feasible=feasible,loss=loss,why=why))
        return options,best

    def request(self,action):
        if self.pending is not None:raise ValueError("Finish the open review before taking another action")
        if self.finished:raise ValueError("Start a new development context")
        options,best=self.options(self.values)
        if action==-1:
            self.ledger.append(dict(tick=sum(v!=0 for v in self.values),action=-1,label="Stop",result=None,
                before=condition_trace(self.table,self.policy,0,self.values),human_override=best!=-1,
                origin="human_development_demo"))
            self.finished=True;self.save();return
        if not isinstance(action,int) or not 0<=action<6 or not options[action]["feasible"]:raise ValueError("That action is unavailable")
        tick=sum(v!=0 for v in self.values)
        record=dict(tick=tick,action=action,label=LABELS[action],before=condition_trace(self.table,self.policy,0,self.values),
                    human_override=action!=best,origin="human_development_demo")
        if action>=4:
            self.pending=dict(topic=action-4,record=record);self.staged=None
        else:
            result=int(self.case.values[action]);self.values[action]=result+1
            record.update(result=result,next_state=list(self.values));self.ledger.append(record)
            self.finished=sum(v!=0 for v in self.values)>=4
        self.save()

    def annotate(self,operation,quote):
        if self.pending is None:raise ValueError("Open a report review first")
        topic=self.pending["topic"];report=self.case.reports[topic]
        if operation not in OPERATIONS[topic]+("abstain",):raise ValueError("Edit does not match this report topic")
        if operation!="abstain" and (not isinstance(quote,str) or not quote.strip() or quote not in report["text"]):
            raise ValueError("Use an exact passage from the open report")
        self.staged=dict(operation=operation,quote=quote if operation!="abstain" else "",report_id=report["id"],
            document_sha256=report["sha256"],semantic_authority="human_attestation",output=2 if operation=="abstain" else OPERATIONS[topic].index(operation))

    def commit(self):
        if self.staged is None or self.pending is None:raise ValueError("Preview an annotation or abstention first")
        a=self.pending["topic"]+4;self.values[a]=self.staged["output"]+1
        record=self.pending["record"];record.update(result=self.staged["output"],annotation=copy.deepcopy(self.staged),next_state=list(self.values))
        self.ledger.append(record);self.pending=None;self.staged=None
        self.finished=sum(v!=0 for v in self.values)>=4;self.save()

    def state(self):
        actual=list(self.values);reference=list(actual)
        # Preview against abstention after the SAME already-paid review tick,
        # so annotation and lost collection time are not conflated.
        if self.pending is not None:reference[self.pending["topic"]+4]=3
        preview=list(reference)
        if self.staged:preview[self.pending["topic"]+4]=self.staged["output"]+1
        i=state_index(preview);j=state_index(reference);options,best=self.options(preview)
        prior_options,_=self.options(reference)
        for option,before in zip(options,prior_options):option["before_loss"]=before["loss"]
        reports=[]
        for t,r in enumerate(self.case.reports):
            read=actual[4+t]!=0 or (self.pending is not None and self.pending["topic"]==t)
            item={k:r[k] for k in ("id","topic","source","arrival","expires")};item["read"]=read
            if read:item.update(text=r["text"],sha256=r["sha256"],provenance=r["provenance"])
            reports.append(item)
        ticks=sum(v!=0 for v in actual)+int(self.pending is not None)
        result=dict(domain=self.domain,context_index=self.index,context_count=len(self.development[self.domain]),
            context=self.case.snapshot.context,scenario_id=digest(self.case.key)[:12],development_only=True,
            ticks=ticks,remaining_sensors=3-sum(v!=0 for v in actual[:4]),reviews=sum(v!=0 for v in actual[4:])+int(self.pending is not None),
            probability=float(self.table["probability"][0,i]),before_probability=float(self.table["probability"][0,j]),
            model_posterior=self.table["model_posterior"][0,i].tolist(),observed=[v-1 if v else None for v in actual[:4]],
            options=options,recommended=best,stop_loss=float(self.table["risk"][0,i]),review_price=self.selection["review_cost"],
            reports=reports,pending_topic=None if self.pending is None else self.pending["topic"],staged=self.staged,
            preview_baseline="Abstention after the same charged review tick" if self.pending is not None else "Current evidence",
            annotation_choices=[] if self.pending is None else list(OPERATIONS[self.pending["topic"]]) + ["abstain"],
            ledger=copy.deepcopy(self.ledger),finished=self.finished,
            scope="Development demonstration; generated notices; human interpretations are not experimental observations.")
        result["graph"]=build(result)
        return result

    def save(self):
        write_json(ROOT/".runtime/repair_interface_session.json",dict(updated_utc=now(),development_only=True,
            scenario_id=digest(self.case.key)[:12],values=list(self.values),pending=self.pending,ledger=self.ledger))

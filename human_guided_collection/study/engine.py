"""Actor-visible state, knowledge updates and strict resource orchestration."""
import json
from dataclasses import dataclass
import torch
from .common import tensor, digest
from .graph import graph_from_history,augment_graph
from .numerics import acquisition, beliefs, pareto
from .synthetic import catalog, SOURCES

@dataclass(frozen=True)
class Options:
    coefficient: float = .5
    cap: float = 2.
    adaptive_reliability: bool = True
    expiry: bool = True
    provenance_grouping: bool = True
    fixed_window: bool = False
    periods: tuple = (1,2,4,1)
    delays: tuple = (1,1,1,2)
    budget: tuple = (15.,10.,2.)
    horizon: int = 12
    allowed_sources: tuple = (True,True,True,True)

METHODS=["autonomous","rules","automatic","agentic","premission","full","list","display","eig","oracle"]
PREDICATES={"nominal":0,"fault_A":1,"fault_B":2,"shared_AB":3,"world_change":4}

class Episode:
    def __init__(self, world, method, likelihood, options=Options()):
        if method=="oracle":
            if world.domain!="synthetic":raise ValueError("The evaluator oracle is synthetic-only")
            import copy
            world=copy.copy(world);world.reports=copy.deepcopy(world.reports)
            if not any(r["id"]=="r3" for r in world.reports):
                text="Evaluator-only correct mechanism: "+world.oracle_predicate
                world.reports.append({"id":"r3","arrival":3,"expires":10,"text":text,
                                      "group":"oracle","sha256":digest(text.encode()),"issue_time":3})
        self.world=world
        self.method=method;self.options=options;self.epoch=0
        self.observations=[];self.pending=[];self.requested=set();self.knowledge={}
        self.records=[];self.invalid=0;self.generations=[]
        self.budget=tensor(options.budget)
        self.cost=tensor([[1,1,0],[2,1,0],[3,2,0],[4,2,1]])
        self.delays=tensor(options.delays)
        self.likelihood=likelihood
        if world.domain=="synthetic":
            self.hypotheses=catalog()
        else:
            labels=world.calibration_labels.long()
            self.hypotheses=torch.stack((labels,torch.zeros_like(labels),torch.full_like(labels,99)),dim=1)
        self.target=self.hypotheses[:,0].to(torch.float64)
        if world.domain=="synthetic":
            prior=torch.where(self.hypotheses[:,1]==0,tensor(.3),tensor(.025))
        else:
            prior=torch.ones(len(self.hypotheses),device="cuda",dtype=torch.float64)
        self.prior=prior/prior.sum()
        self.last_actor=None

    def packet_tick(self, source):
        return (self.epoch//self.options.periods[source])*self.options.periods[source]

    def receive(self):
        remain=[]
        for packet in self.pending:
            if packet["arrival"]>self.epoch:
                remain.append(packet);continue
            value=int(self.world.values[packet["acquired"],packet["source"]])
            packet["value"]=None if value<0 else value
            self.observations.append(packet)
            if value>=0 and self.options.adaptive_reliability:
                for group,pair in packet["group_forecasts"].items():
                    if group in self.knowledge:
                        full,removed=pair
                        full=full if value else 1-full
                        removed=removed if value else 1-removed
                        update=.5*(tensor(full).clamp_min(1e-9)/tensor(removed).clamp_min(1e-9)).log()
                        item=self.knowledge[group]
                        # Reliability math remains on CUDA; scalar storage is ledger I/O.
                        new=(tensor(item["logodds"])+update).clamp(-2.944438979,2.944438979)
                        item["logodds"]=float(new)
            # Exposure to unavailable/missing values never makes them evidence.
        self.pending=remain
        if self.options.expiry:
            self.knowledge={g:k for g,k in self.knowledge.items() if k["expires"]>self.epoch}

    def evidence(self):
        log=torch.zeros(len(self.prior),device="cuda",dtype=torch.float64)
        # The real stream is replayed as a refreshed sensor snapshot. The
        # calibration likelihood models latest values, not independent repeats.
        observations=self.observations
        if self.world.domain!="synthetic":
            latest={}
            for o in observations:
                if o["value"] is not None:
                    latest[o["source"]]=o
            observations=list(latest.values())
        for o in observations:
            if o["value"] is None: continue
            p=self.likelihood[o["acquired"],:,o["source"]]
            log+=(p if o["value"] else 1-p).clamp_min(1e-12).log()
        return log

    def state(self):
        groups=list(sorted(self.knowledge))
        factors=[];weights=[]
        for group in groups:
            item=self.knowledge[group]
            if item["predicate"] in PREDICATES:
                compat=(self.hypotheses[:,1]==PREDICATES[item["predicate"]]).to(torch.float64)
            else:
                compat=self.target if item["predicate"]=="high_flow" else 1-self.target
            rho=tensor(item["logodds"]).sigmoid()
            alpha=tensor(item["logodds"]).clamp(-self.options.cap,self.options.cap)
            factors.append(alpha*(2*compat-1))
            validity=max(0.,min(1.,(item["expires"]-self.epoch)/4)) if self.options.expiry else 1.
            weights.append(4*rho*(1-rho)*validity)
        factors=torch.stack(factors) if factors else self.prior.new_empty((0,len(self.prior)))
        weights=torch.stack(weights) if weights else self.prior.new_empty((0,))
        posterior=beliefs(self.prior,self.evidence(),factors)
        acquisitions=torch.tensor([self.packet_tick(s) for s in range(4)],device="cuda")
        source=torch.arange(4,device="cuda")
        candidate=self.likelihood[acquisitions,:,source]
        coefficient=0. if self.method=="eig" else self.options.coefficient
        info=acquisition(posterior,candidate,self.target,weights,coefficient)
        available=tensor([(s,self.packet_tick(s)) not in self.requested for s in range(4)],dtype=torch.bool)
        if self.world.domain!="synthetic":
            # Each real source is acquired once. The empirical trajectory
            # mixture models their joint dependence; no repeated-value inflation.
            available &= tensor([not any(source==s for source,_ in self.requested)
                                 for s in range(4)],dtype=torch.bool)
        feasible=(self.cost<=self.budget[None,:]+1e-9).all(1)&available
        feasible &= tensor(self.options.allowed_sources,dtype=torch.bool)
        feasible &= self.epoch+self.delays<self.options.horizon
        frontier=pareto(info["score"],self.cost,self.delays,feasible)
        denominator=self.cost@tensor([1.,.5,2.])
        utility=info["score"]/denominator
        # A fixed preference orders the feasible Pareto set. Dominated actions
        # cannot be revived by a scalar ratio.
        candidates=torch.where(frontier,utility,tensor(-float("inf")))
        action=int(candidates.argmax()) if bool(frontier.any()) and float(candidates.max())>1e-12 else -1
        info.update(feasible=feasible,frontier=frontier,utility=utility,posterior=posterior,
                    candidate=candidate,groups=groups,action=action,factors=factors,weights=weights)
        return info

    def public_view(self, info):
        history=[{k:o[k] for k in ("id","source","acquired","arrival","value")} for o in self.observations]
        graph=graph_from_history(history,self.epoch,self.options.fixed_window)
        options=[]
        for s in range(4):
            options.append({"source":SOURCES[s],"id":s,"description":self.world.source_names[s],
                "acquired":self.packet_tick(s),"arrival":self.epoch+self.options.delays[s],
                "cost":self.cost[s].tolist(),"feasible":bool(info["feasible"][s]),
                "pareto":bool(info["frontier"][s]),"gain":float(info["gain"][s]),
                "verification":float(info["verification"][s]),"score":float(info["score"][s]),
                "preference_score":float(info["utility"][s])})
        reports=self.world.available_reports(self.epoch)[-2:]
        graph=augment_graph(graph,reports,self.knowledge,options,self.world.source_names)
        view={"episode":digest(self.world.key)[:12],"domain":self.world.domain,
              "epoch":self.epoch,"deadline":self.options.horizon-1,
              "source_descriptions":self.world.source_names,
              "remaining":self.budget.tolist(),"observations":history,
              "reports":[{k:r[k] for k in ("id","text","arrival","expires","group")} for r in reports],
              "knowledge":[{k:v for k,v in item.items() if k!="logodds"} for item in self.knowledge.values()],
              "current_target_probability":float(info["target_probability"]),
              "feasible_action_ids":[o["id"] for o in options if o["feasible"]],
              "pending_requests":[{k:p[k] for k in ("id","source","acquired","arrival")} for p in self.pending],
              "previous_decision":({"action":self.records[-1]["action"],
                  "intervention_outcome":(self.records[-1]["intervention"] or {}).get("reason")}
                  if self.records else None),
              "options":options}
        if self.world.start_time: view["episode_start_utc"]=self.world.start_time
        if self.method in ("automatic","agentic"):
            # Same collected observations; no unobserved values or oracle facts.
            view["relationship_note"]="Associations can be inferred from the listed observations. Report claims may be mistaken."
        elif self.method=="list":
            view["node_table"]=[{k:v for k,v in n.items() if k not in ("x","y")} for n in graph["nodes"]]
            view["relation_table"]=graph["edges"]
            view["window"]=graph["window"]
            view["window_scores"]=graph["window_scores"]
            view["layout_device"]=graph["layout_device"]
        else:
            view["graph"]={**graph,"nodes":[{k:v for k,v in n.items() if k not in ("x","y")} for n in graph["nodes"]]}
        return view,graph

    def apply_generation(self, record):
        self.generations.append(record)
        outcome={"accepted":False,"reason":"","proposal":None}
        try:
            if record["finish_reason"]=="length": raise ValueError("generation truncated")
            if record["finish_reason"]!="stop":raise ValueError("actor unavailable: "+record["finish_reason"])
            proposal=json.loads(record["text"])
            outcome["proposal"]=proposal
            if proposal["report_id"]=="none":
                if proposal["predicate"]!="abstain": raise ValueError("uncited annotation")
                outcome["reason"]="abstained";return outcome
            reports={r["id"]:r for r in self.world.available_reports(self.epoch)[-2:]}
            if proposal["report_id"] not in reports: raise ValueError("report is unavailable")
            report=reports[proposal["report_id"]]
            group=report["group"] if self.options.provenance_grouping else report["id"]
            if proposal["predicate"]=="abstain":
                existed=self.knowledge.pop(group,None) is not None
                outcome.update(accepted=existed,reason="retracted" if existed else "no_change");return outcome
            allowed=set(PREDICATES) if self.world.domain=="synthetic" else {"high_flow","low_flow"}
            if proposal["predicate"] not in allowed: raise ValueError("predicate outside domain schema")
            quote=proposal["quote"]
            if len(quote)>180: raise ValueError("citation exceeds the registered length limit")
            if not quote or quote not in report["text"]: raise ValueError("quote is not exact report evidence")
            if not .05<=float(proposal["confidence"])<=.95: raise ValueError("invalid confidence")
            if self.method in ("agentic","display"):
                outcome["reason"]="display_only";return outcome
            confidence=tensor(proposal["confidence"])
            logodds=float(torch.logit(confidence))
            previous=self.knowledge.get(group)
            if previous and previous["predicate"]==proposal["predicate"]:
                logodds=previous["logodds"]
            self.knowledge[group]={"predicate":proposal["predicate"],"quote":quote,
                "report_id":report["id"],"group":group,"document_sha256":report["sha256"],
                "passage_offsets":[report["text"].index(quote),report["text"].index(quote)+len(quote)],
                "confidence":float(confidence),"logodds":logodds,"accepted_epoch":self.epoch,
                "expires":report["expires"],"reason":proposal["reason"]}
            outcome.update(accepted=True,reason="knowledge_updated")
        except (ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:
            self.invalid+=1;outcome["reason"]=str(exc)
        return outcome

    def step(self, generation=None, override=None):
        before=self.state();intervention=None
        if generation is not None:
            intervention=self.apply_generation(generation)
        after=self.state()
        action=after["action"]
        if override is not None:
            if not isinstance(override,int) or override < -1 or override > 3:
                raise ValueError("Collection choice must be wait (-1) or source 0–3")
            if override>=0 and not bool(after["feasible"][override]):
                raise ValueError("Requested collection violates availability, budget, or deadline")
            action=override
        if self.method=="agentic" and intervention and intervention["proposal"]:
            requested=int(intervention["proposal"]["select"])
            if requested==-1: action=-1
            elif 0<=requested<4 and bool(after["feasible"][requested]): action=requested
            else: self.invalid+=1
        budget_before=self.budget.tolist()
        if action>=0:
            if not bool(after["feasible"][action]): raise AssertionError("infeasible action")
            tick=self.packet_tick(action)
            self.requested.add((action,tick))
            self.budget-=self.cost[action]
            candidate=after["candidate"][action]
            forecasts=(after["posterior"]*candidate[None,:]).sum(-1)
            group_forecasts={g:[float(forecasts[0]),float(forecasts[i+1])]
                             for i,g in enumerate(after["groups"])}
            self.pending.append({"id":f"{SOURCES[action]}:{tick}","source":action,
                "acquired":tick,"requested":self.epoch,"arrival":self.epoch+self.options.delays[action],
                "forecast":float(forecasts[0]),"group_forecasts":group_forecasts})
        numerical={}
        for key in ("gain","verification","score","forecast_one","feasible","frontier","utility",
                    "target_probability","branch_target_probability","group_disagreement"):
            numerical[key]=after[key].tolist()
        record={"epoch":self.epoch,"observations":[dict(o) for o in self.observations],
            "knowledge":{g:dict(k) for g,k in self.knowledge.items()},
            "budget_before":budget_before,"budget_after":self.budget.tolist(),
            "intervention":intervention,"action":action,"human_override":override,"numeric":numerical,
            "before_score":before["score"].tolist(),"history_sha256":digest(
                [{k:o[k] for k in ("id","source","acquired","arrival","value")} for o in self.observations])}
        self.records.append(record)
        self.epoch+=1
        return record

    def result(self):
        p=float(self.state()["target_probability"]) if self.epoch<12 else self.records[-1]["numeric"]["target_probability"]
        return {"id":self.world.key,"group":self.world.group,"domain":self.world.domain,
                "regime":self.world.regime,"condition":self.world.condition,"method":self.method,
                "probability":p,"truth":self.world.truth,"brier":float((tensor(p)-tensor(self.world.truth)).square()),
                "spent":(tensor(self.options.budget)-self.budget).tolist(),"invalid":self.invalid,
                "annotations":sum(bool(r["intervention"] and r["intervention"]["accepted"]) for r in self.records),
                "actions":sum(r["action"]>=0 for r in self.records),"reviews":len(self.generations),
                "output_tokens":sum(r["output_tokens"] for r in self.generations),
                "fresh_output_tokens":sum(r["output_tokens"] for r in self.generations if not r.get("served_from_cache",False)),
                "cached_reviews":sum(bool(r.get("served_from_cache",False)) for r in self.generations)}

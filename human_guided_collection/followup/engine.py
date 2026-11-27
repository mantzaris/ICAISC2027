"""Recurring constrained collection, exact provenance, and online intervention."""
import math
import torch
from study.common import tensor, digest
from study.numerics import beliefs, pareto
from study.graph import graph_from_history
from .actors import passages
from .data import PREDICATES
from .numerics import scores, native_conditional


class Episode:
    def __init__(self, world, name, rule="eig", coefficient=0., interaction="automatic", gate=True):
        self.world = world; self.name = name; self.rule = rule; self.coefficient = coefficient
        self.interaction = interaction; self.gate = gate; self.epoch = 0
        self.log_evidence = torch.zeros_like(world.prior)
        self.costs = tensor([[1, 1, 0], [1, 1, 0], [1, 1, 0], [3, 2, 1]])
        self.budget = tensor([3, 2, 1]); self.total_spent = tensor([0, 0, 0])
        self.knowledge = {}; self.observations = []; self.pending = []
        self.records = []; self.generations = []; self.annotations = []; self.invalid = 0

    def receive(self):
        if self.epoch in (4, 8): self.budget = tensor([3, 2, 1])
        for item in self.pending:
            if item["arrival"] != self.epoch: raise AssertionError("Unexpected delay")
            observed = int(self.world.values[item["acquired"], item["source"]])
            value = None if observed < 0 else observed
            if value is not None:
                p = item["likelihood"] if value else 1 - item["likelihood"]
                self.log_evidence += p.clamp_min(1e-12).log()
                for group, forecast in item["forecasts"].items():
                    current = self.knowledge.get(group)
                    # Credit only the exact immutable claim version that forecast.
                    if current is not None and current["version"] == forecast["version"]:
                        full, removed = tensor(forecast["probabilities"])
                        if not value: full, removed = 1 - full, 1 - removed
                        updated = (tensor(current["logodds"]) + .5 * (full.clamp_min(1e-9) / removed.clamp_min(1e-9)).log()).clamp(-2.944438979, 2.944438979)
                        current["logodds"] = float(updated)
            self.observations.append({k: item[k] for k in ("id", "source", "acquired", "arrival")} | {"value": value})
        self.pending = []
        self.knowledge = {g: k for g, k in self.knowledge.items() if k["expires"] > self.epoch}

    def available_reports(self):
        return [r for r in self.world.reports if r["arrival"] <= self.epoch < r["expires"]]

    def compatibility(self, item):
        if self.world.domain == "synthetic":
            result = self.world.hypotheses[:, 1] == PREDICATES.index(item["predicate"])
            if item["predicate"] != "nominal": result &= self.world.hypotheses[:, 2] == item["onset"]
            return result.double()
        start = item["accepted_epoch"]; end = min(12, start + 4)
        source = {"rain_likely": 2, "rain_unlikely": 2, "upstream_rising": 0, "downstream_rising": 3}[item["predicate"]]
        values = self.world.features[start:end, :, source]
        positive = (values == 1).any(0)
        known_negative = (values == 0).all(0)
        result = torch.where(positive, tensor(1.), torch.where(known_negative, tensor(0.), tensor(.5)))
        return 1 - result if item["predicate"] == "rain_unlikely" else result

    def state(self):
        groups = sorted(self.knowledge); factors = []; weights = []
        for group in groups:
            item = self.knowledge[group]; logodds = tensor(item["logodds"]); rho = logodds.sigmoid()
            factors.append(logodds.clamp(-2, 2) * (2 * self.compatibility(item) - 1))
            weights.append(4 * rho * (1 - rho) * min(1., (item["expires"] - self.epoch) / 4))
        factors = torch.stack(factors) if factors else self.world.prior.new_empty((0, len(self.world.prior)))
        weights = torch.stack(weights) if weights else self.world.prior.new_empty(0)
        posterior = beliefs(self.world.prior, self.log_evidence, factors)
        candidate = (self.world.features[self.epoch].T if self.world.domain == "synthetic"
                     else native_conditional(self.world.features, self.epoch, self.observations))
        info = scores(posterior, candidate, self.world.target, weights, self.coefficient, self.rule)
        feasible = (self.costs <= self.budget[None, :] + 1e-12).all(1)
        feasible &= self.epoch in (0, 2, 4, 6, 8, 10)
        frontier = pareto(info["score"], self.costs, tensor([1, 1, 1, 1]), feasible)
        preference = info["score"] / (self.costs @ tensor([1., .5, 2.]))
        allowed = torch.where(frontier, preference, tensor(-float("inf")))
        action = int(allowed.argmax()) if bool(frontier.any()) and float(allowed.max()) > 1e-12 else -1
        info.update(posterior=posterior, candidate=candidate, groups=groups, weights=weights,
                    feasible=feasible, frontier=frontier, preference=preference, action=action)
        return info

    def public_view(self, interactive=False, representation="graph"):
        # Procedural documents define the schema but cannot assert a current
        # event predicate. This uses source role, never the hidden semantic label.
        eligible = [r for r in self.available_reports() if r["group"] != "protocol"]
        view = dict(domain=self.world.domain, epoch=self.epoch, context=self.world.context,
                    episode_start_utc=self.world.start_time, passages=passages(eligible))
        if not interactive: return view
        info = self.state()
        history = [dict(o) for o in self.observations]
        graph = graph_from_history(history, self.epoch)
        graph["nodes"] = [{k: v for k, v in n.items() if k not in ("x", "y")} for n in graph["nodes"]]
        for source, description in enumerate(self.world.source_names):
            graph["nodes"].append(dict(id=f"source:{source}", kind="source", label=description))
        for group, item in sorted(self.knowledge.items()):
            claim_id = "claim:" + group; report_id = "report:" + item["report_id"]
            graph["nodes"].extend([dict(id=report_id, kind="report", label=item["report_id"]),
                                   dict(id=claim_id, kind="annotation", label=item["predicate"], confidence=item["confidence"])])
            graph["edges"].append(dict(source=report_id, target=claim_id, type="cites", weight=1.))
            targets = {"fault_A": [0, 2], "fault_B": [1, 2], "shared_AB": [0, 1, 2],
                       "nominal": [0, 1, 2, 3], "world_change": [0, 1, 3],
                       "rain_likely": [2], "rain_unlikely": [2], "upstream_rising": [0, 1], "downstream_rising": [3]}[item["predicate"]]
            for source in targets: graph["edges"].append(dict(source=claim_id, target=f"source:{source}", type="proposed_effect", weight=item["confidence"]))
        view.update(observations=history, remaining=self.budget.tolist(),
                    current_probability=float(info["target_probability"]),
                    knowledge=[{k: v for k, v in item.items() if k != "logodds"} for item in self.knowledge.values()],
                    options=[dict(source=s, description=self.world.source_names[s], feasible=bool(info["feasible"][s]),
                                  information=float(info["gain"][s]), verification=float(info["ipv"][s]), score=float(info["score"][s])) for s in range(4)])
        if representation == "list":
            view.update(node_table=graph["nodes"], relation_table=graph["edges"], window=graph["window"])
        else: view["graph"] = graph
        return view

    def apply(self, annotation):
        if annotation is None: return None
        self.annotations.append(annotation)
        proposal = annotation.get("proposal")
        if not proposal:
            if annotation["status"] not in ("abstained", "no_available_passages"):
                self.invalid += 1
            return dict(accepted=False, reason=annotation["status"])
        if self.gate and not annotation.get("verified", False):
            return dict(accepted=False, reason="semantic_gate_rejected")
        passage = proposal["passage_record"]
        reports = {r["id"]: r for r in self.available_reports()}
        report = reports.get(passage["report_id"])
        if (report is None or passage["document_sha256"] != report["sha256"] or
            report["text"][passage["offset"]:passage["offset"] + len(passage["text"])] != passage["text"]):
            raise AssertionError("Unavailable or modified citation")
        if report["group"] == "protocol":
            return dict(accepted=False, reason="procedural_source_cannot_assert_event")
        confidence = .65 if proposal["confidence"] == "moderate" else .80
        group = passage["group"]
        version = digest([passage["document_sha256"], passage["offset"], proposal["predicate"], proposal["onset"],
                          self.epoch if self.world.domain == "real" else None])
        previous = self.knowledge.get(group)
        # Same semantics and time scope preserve learned reliability on reissue.
        same = previous and previous["predicate"] == proposal["predicate"] and previous["onset"] == proposal["onset"]
        same = same and self.world.domain == "synthetic"
        logodds = previous["logodds"] if same else float(torch.logit(tensor(confidence)))
        self.knowledge[group] = dict(predicate=proposal["predicate"], onset=proposal["onset"], quote=passage["text"],
            report_id=passage["report_id"], passage_id=passage["id"], group=group,
            document_sha256=passage["document_sha256"], passage_offsets=[passage["offset"], passage["offset"] + len(passage["text"])],
            confidence=confidence, logodds=logodds, accepted_epoch=self.epoch, expires=passage["expires"], version=version)
        return dict(accepted=True, reason="knowledge_updated", version=version)

    def step(self, annotation=None, override=None):
        before = self.state()
        if override is not None:
            if type(override) is not int or override not in (-1, 0, 1, 2, 3):
                raise ValueError("Choose wait (-1) or source 0--3")
            if override >= 0 and not bool(before["feasible"][override]):
                raise ValueError("Choice violates the access window or resource budget")
        outcome = self.apply(annotation); info = self.state()
        action = info["action"] if override is None else override
        if action >= 0:
            if not bool(info["feasible"][action]): raise AssertionError("Infeasible action")
            forecasts = {g: dict(version=self.knowledge[g]["version"], probabilities=[float(info["branch_forecast"][0, action]), float(info["branch_forecast"][i + 1, action])]) for i, g in enumerate(info["groups"])}
            self.pending.append(dict(id=f"{action}:{self.epoch}", source=action, acquired=self.epoch,
                                     arrival=self.epoch + 1, likelihood=info["candidate"][action].clone(), forecasts=forecasts))
            self.budget -= self.costs[action]; self.total_spent += self.costs[action]
        # Same-history comparison isolates the equation's immediate action effect.
        eig_frontier = pareto(info["gain"], self.costs, tensor([1, 1, 1, 1]), info["feasible"])
        eig_utility = torch.where(eig_frontier, info["gain"] / (self.costs @ tensor([1., .5, 2.])), tensor(-float("inf")))
        eig_action = int(eig_utility.argmax()) if bool(eig_frontier.any()) and float(eig_utility.max()) > 1e-12 else -1
        keys = ("gain", "verification", "ipv", "committee", "brier_gain", "latent_gain", "score", "target_probability",
                "branch_target_probability", "branch_forecast", "target_influence", "predictive_discrimination", "feasible", "frontier", "preference")
        record = dict(epoch=self.epoch, observations=[dict(o) for o in self.observations],
                      knowledge={g: dict(k) for g, k in self.knowledge.items()}, intervention=outcome,
                      action=action, human_override=override, before_action=before["action"], eig_action=eig_action,
                      budget_after=self.budget.tolist(), numeric={k: info[k].tolist() for k in keys})
        self.records.append(record); self.epoch += 1
        return record

    def result(self):
        p = self.records[-1]["numeric"]["target_probability"]
        return dict(id=self.world.key, group=self.world.group, domain=self.world.domain, condition=self.world.condition,
                    regime=self.world.regime, method=self.name, rule=self.rule, coefficient=self.coefficient,
                    probability=p, truth=self.world.truth, brier=float((tensor(p) - self.world.truth).square()),
                    spent=self.total_spent.tolist(), actions=sum(r["action"] >= 0 for r in self.records),
                    post_review_actions=sum(r["epoch"] >= 4 and r["action"] >= 0 for r in self.records),
                    changed_by_annotation=sum(r["action"] != r["before_action"] for r in self.records),
                    changed_by_equation=sum(r["action"] != r["eig_action"] for r in self.records),
                    accepted=sum(bool(r["intervention"] and r["intervention"]["accepted"]) for r in self.records),
                    reviews=len(self.annotations), invalid=self.invalid)

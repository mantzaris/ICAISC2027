"""Human-operated development demonstrator for the frozen follow-up controller.

Human attestations replace the surrogate semantic gate only in this demonstration.
They are explicitly recorded and never mixed into agent evaluation runs.
"""
import copy
import json
import torch
from study.common import ROOT, digest, tensor, write_json, now
from . import actors
from .data import synthetic, prepare_native
from .engine import Episode


class Workbench:
    def __init__(self):
        self.native_worlds = None
        self.reset()

    def scenarios(self):
        if self.native_worlds is None:
            self.native_worlds = prepare_native("development")
        return [dict(id=w.key, label=w.regime.title() + " · " + w.start_time[:10]) for w in self.native_worlds]

    def reset(self, regime="shared_fault", condition="useful", domain="synthetic", native_id=None):
        path = ROOT / "followup/selection.json"
        coefficient = json.loads(path.read_text())["ipv"] if path.exists() else 4.
        if domain == "real":
            self.scenarios()
            candidates = [w for w in self.native_worlds if native_id is None or w.key == native_id]
        elif domain == "synthetic":
            candidates = [w for w in synthetic("development", 2) if w.regime == regime and w.condition == condition]
        else:
            raise ValueError("Unknown scenario domain")
        if not candidates: raise ValueError("Unknown development scenario")
        self.episode = Episode(candidates[0], "human_demo", "ipv", coefficient, "human")
        self.episode.receive()
        self.staged = None; self.preview_result = None; self.events = []

    def annotate(self, proposal):
        if self.episode.epoch >= 12: raise ValueError("Episode finished; start a new scenario")
        report = next((r for r in self.episode.available_reports() if r["id"] == proposal.get("report_id")), None)
        if not report or report["group"] == "protocol": raise ValueError("Choose an available event report")
        quote = proposal.get("quote", "")
        if not isinstance(quote, str) or not 1 <= len(quote) <= 300 or quote not in report["text"]:
            raise ValueError("Citation must be an exact available passage, up to 300 characters")
        confidence = proposal.get("confidence")
        if confidence not in (.65, .8): raise ValueError("Choose moderate (0.65) or strong (0.80) support")
        view = self.episode.public_view()
        offset = report["text"].index(quote)
        passage = dict(id="human:" + digest([report["sha256"], offset, quote])[:16],
                       report_id=report["id"], document_sha256=report["sha256"], offset=offset,
                       text=quote, group=report["group"], arrival=report["arrival"], expires=report["expires"])
        view["passages"] = [passage]
        onset = proposal.get("onset", 99)
        if self.episode.world.domain == "real" or proposal.get("predicate") in ("nominal", "abstain"): onset = 99
        raw = dict(passage=passage["id"], predicate=proposal.get("predicate"), onset=onset,
                   confidence="moderate" if confidence == .65 else "strong", reason="Operator attestation from cited report.")
        record = dict(text=json.dumps(raw), finish_reason="stop", origin="human_interface")
        parsed, status = actors.parse(record, view)
        if parsed is None and status != "abstained": raise ValueError(status)
        annotation = dict(proposal=parsed, status=status, verified=True,
                          semantic_authority="human_attestation", human_record=record,
                          review_epoch=self.episode.epoch)
        preview = copy.deepcopy(self.episode)
        outcome = preview.apply(annotation)
        if not outcome["accepted"] and outcome["reason"] != "abstained": raise ValueError(outcome["reason"])
        self.staged = annotation; self.preview_result = outcome
        self.events.append("Human annotation staged; inspect the updated collection scores.")

    def state(self):
        base = self.episode; preview = copy.deepcopy(base); preview.epoch = min(base.epoch, 11)
        before = preview.state()
        if self.staged: preview.apply(self.staged)
        info = preview.state(); view = preview.public_view(True)
        options = []
        for s in range(4):
            feasible = bool(info["feasible"][s]); frontier = bool(info["frontier"][s]); why = []
            if preview.epoch % 2: why.append("next collection window is the next even step")
            if bool((preview.costs[s] > preview.budget).any()): why.append("resource budget exceeded; refresh at steps 4 and 8")
            if feasible:
                why.append("dominated by another feasible option" if not frontier else
                           "highest preference score on the feasible frontier" if s == info["action"] else
                           "lower score under the declared resource preference")
            options.append(dict(id=s, source="ABCD"[s], description=base.world.source_names[s],
                arrival=base.epoch + 1, acquired=base.epoch, feasible=feasible, pareto=frontier,
                gain=float(info["gain"][s]), verification=float(info["ipv"][s]), score=float(info["score"][s]),
                before_score=float(before["score"][s]), cost=preview.costs[s].tolist(), why=why))
        reports = [r for r in preview.available_reports() if r["group"] != "protocol"]
        graph = decorate_graph(view["graph"], reports, preview.knowledge, options)
        choices = ([["rain_likely", "Rain expected within eight hours"], ["rain_unlikely", "No rain expected within eight hours"],
                    ["upstream_rising", "Upstream river expected to rise"], ["downstream_rising", "Downstream river expected to rise"]]
                   if base.world.domain == "real" else
                   [["shared_AB", "A and B share a polarity fault"], ["fault_A", "Only A has a polarity fault"],
                    ["fault_B", "Only B has a polarity fault"], ["world_change", "The process state changes"],
                    ["nominal", "Correct polarity and unchanged process state"]])
        choices.append(["abstain", "Make no new annotation"])
        return dict(domain=base.world.domain, epoch=base.epoch, deadline=11, finished=base.epoch >= 12,
            current_target_probability=float(info["target_probability"]), remaining=base.budget.tolist(),
            observations=view["observations"], graph=graph, reports=reports,
            knowledge=[dict(k) for k in preview.knowledge.values()], options=options, recommended=info["action"],
            staged=self.preview_result, score_weight=base.coefficient, events=self.events[-5:],
            pending=[{k: p[k] for k in ("source", "acquired", "arrival")} for p in base.pending],
            ledger=[{k: r[k] for k in ("epoch", "action", "human_override", "budget_after", "intervention")} for r in base.records],
            mode="Live CUDA · IPV follow-up · development", method_version="followup_ipv",
            scenario_id=base.world.key, episode_start_utc=base.world.start_time,
            source_descriptions=base.world.source_names, annotation_choices=choices, annotation_max_length=300,
            scenario_description=(base.world.regime.title() + " · " + base.world.start_time[:10] +
                " · Predict downstream discharge rising >10% at +46 hours" if base.world.domain == "real" else
                "Synthetic development · Predict the final binary process state"))

    def step(self, choice=None):
        if self.episode.epoch >= 12: raise ValueError("Episode finished; start a new scenario")
        preview = copy.deepcopy(self.episode)
        preview.step(self.staged, override=choice)
        result = self.episode.step(self.staged, override=choice)
        self.staged = None; self.preview_result = None
        self.events.append("Step " + str(result["epoch"]) + ": " + ("wait" if result["action"] < 0 else "requested " + "ABCD"[result["action"]]))
        if self.episode.epoch < 12: self.episode.receive()
        write_json(ROOT / ".runtime/followup_interface_session.json", dict(updated_utc=now(), development_demo=True,
                   records=self.episode.records, annotations=self.episode.annotations))


def decorate_graph(graph, reports, knowledge, options):
    """Complete the operator view without changing the frozen agent serialization."""
    graph = copy.deepcopy(graph); nodes = graph["nodes"]; edges = graph["edges"]
    for node in nodes:
        if "kind" not in node: node.update(kind="observation", label=node["id"])
        if node["kind"] == "source": node["source"] = int(node["id"].split(":")[1])
        if node["kind"] == "annotation":
            group = node["id"].removeprefix("claim:")
            node.update(knowledge[group])
        if node["kind"] == "report": node["report_id"] = node["id"].removeprefix("report:")
    ids = {n["id"] for n in nodes}
    for report in reports:
        identity = "report:" + report["id"]
        if identity not in ids:
            nodes.append(dict(id=identity, kind="report", label=report["id"], report_id=report["id"],
                              group=report["group"], expires=report["expires"], document_sha256=report["sha256"]))
    for node in list(nodes):
        if node["kind"] == "observation":
            edges.append(dict(source=f"source:{node['source']}", target=node["id"], type="measures", weight=1.))
    for option in options:
        identity = "action:" + str(option["id"])
        nodes.append(dict(id=identity, kind="action", label="Collect " + option["source"], action=option["id"],
                          score=option["score"], feasible=option["feasible"]))
        edges.append(dict(source=identity, target=f"source:{option['id']}", type="collects", weight=1.))
    index = {n["id"]: i for i, n in enumerate(nodes)}
    assert len(index) == len(nodes)
    adjacency = torch.zeros((len(nodes), len(nodes)), device="cuda", dtype=torch.float64)
    for edge in edges:
        i, j = index[edge["source"]], index[edge["target"]]
        adjacency[i, j] = adjacency[j, i] = min(2., max(.1, abs(edge["weight"])))
    centers = dict(observation=-1.5, source=-.5, report=1.5, annotation=.7, action=-2.4)
    anchors = tensor([[centers[n["kind"]], (int(digest(n["id"])[:4], 16) / 65535 - .5) * 3] for n in nodes])
    positions = anchors.clone()
    for _ in range(50):
        delta = positions[:, None, :] - positions[None, :, :]
        distance = delta.square().sum(-1).clamp_min(.04)
        force = (.012 * delta / distance[:, :, None] - .006 * adjacency[:, :, None] * delta).sum(1)
        positions = (positions + force + .04 * (anchors - positions)).clamp(-3., 3.)
    for node, xy in zip(nodes, positions.tolist()): node.update(x=xy[0], y=xy[1])
    return graph

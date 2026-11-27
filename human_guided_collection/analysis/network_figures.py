"""Expanded development trace networks for publication, with CUDA layouts.

These cumulative provenance views extend the compact actor graph for explanation.
They are not new experimental interfaces or outcomes. Case selection is fixed by
development identifier and report condition, never loss, target or model benefit.
"""
from collections import Counter
import gzip
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
import torch

from analysis.figures import setup, save
from study.common import ROOT, digest, tensor, write_json, now
from study.graph import graph_from_history, augment_graph

EPOCH = 9
SPECS = (("synthetic", "development_masked_v7", "useful"),
         ("native", "development_grid_v7_real_1p0", None))
STYLE = {
    "source": ("#0072B2", "s", 110, "Source"),
    "packet": ("#70BAD0", "o", 64, "Returned packet"),
    "observation": ("#B6D5E1", "o", 44, "Event label"),
    "report": ("#E69F00", "s", 105, "Report"),
    "provenance": ("#986A44", "h", 83, "Provider group"),
    "annotation": ("#9D4F9E", "D", 110, "Active claim"),
    "review": ("#B58ABD", "^", 76, "Review/proposal"),
    "decision": ("#66717D", "o", 57, "Decision"),
    "belief": ("#D6BB39", "o", 145, "Target forecast"),
    "action": ("#009E73", "s", 105, "Candidate"),
    "resource": ("#CE6765", "h", 91, "Budget"),
}
EDGE_STYLE = {
    "observed": ("#799DA9", "-", .85, .6),
    "two_step": ("#9DB6C0", ":", .6, .4),
    "cites": ("#BA861C", "-", 1.1, .8),
    "proposal_citation": ("#BA861C", "--", .8, .65),
    "proposed_effect": ("#9D4F9E", "-", 1.1, .8),
    "revises": ("#9D4F9E", "--", .9, .65),
    "updates": ("#9D4F9E", "-", 1.15, .85),
    "cost": ("#BD7774", "--", .7, .65),
    "next": ("#6D747B", "--", .9, .65),
    "returned": ("#4494AD", "-", .8, .65),
    "evidence": ("#4494AD", "-", .85, .65),
}


def select_record(tag, condition):
    folder = ROOT / "runs" / tag
    configuration = json.loads((folder / "configuration.json").read_text())
    if configuration["args"]["split"] != "development":
        raise ValueError("Publication examples must use development records")
    rows = json.loads((folder / "summary.json").read_text())
    eligible = [r for r in rows if r["method"] == "full"
                and (condition is None or r["condition"] == condition)]
    selected = min(eligible, key=lambda r: r["id"])
    path = folder / (digest([selected["id"], "full"])[:24] + ".json.gz")
    with gzip.open(path, "rt") as stream:
        data = json.load(stream)
    return data, path


def short_predicate(value):
    return {"world_change": "change", "shared_AB": "shared A/B",
            "fault_A": "fault A", "fault_B": "fault B",
            "high_flow": "high flow", "low_flow": "low flow"}.get(value, value)


def expanded_graph(data):
    record = data["records"][EPOCH]
    history = record["observations"]
    if any(o["arrival"] > EPOCH for o in history):
        raise ValueError("A future packet entered the figure")
    reports = sorted((r for r in data["world"]["reports"] if r["arrival"] <= EPOCH),
                     key=lambda r: (r["arrival"], r["id"]))
    options = [{"source": "ABCD"[s], "id": s,
                "score": record["numeric"]["score"][s],
                "feasible": record["numeric"]["feasible"][s]} for s in range(4)]
    base = augment_graph(graph_from_history(history, EPOCH, data["options"]["fixed_window"]),
                         reports, record["knowledge"], options, data["world"]["source_names"])
    nodes = {node["id"]: dict(node) for node in base["nodes"]}
    edges = [dict(edge) for edge in base["edges"]]

    def node(identifier, kind, label, **attributes):
        if identifier in nodes:
            raise ValueError("Duplicate expanded node " + identifier)
        nodes[identifier] = {"id": identifier, "kind": kind, "label": label, **attributes}

    def edge(source, target, kind, weight=1.):
        edges.append({"source": source, "target": target, "type": kind, "weight": weight})

    for item in nodes.values():
        if item["kind"] == "source":
            item["description"] = item["label"]
            item["label"] = "Source " + "ABCD"[item["source"]]
        elif item["kind"] == "observation":
            item["label"] = "event " + "ABCD"[item["source"]] + "=" + str(item["value"])
        elif item["kind"] == "annotation":
            item["label"] = short_predicate(item["label"]) + "\nc=" + f"{item['confidence']:.2f}"
        elif item["kind"] == "action":
            item["label"] = "Collect " + "ABCD"[item["action"]] + ("" if item["feasible"] else " ×")
            item["label"] += "\nS=" + f"{item['score']:.3f}"

    group_ids = sorted({r["group"] for r in reports})
    for i, group in enumerate(group_ids):
        node("group:" + group, "provenance", "G" + str(i + 1), group=group)
    for report in reports:
        item = nodes["report:" + report["id"]]
        item.update(label=report["id"] + "\narr " + str(report["arrival"]),
                    document_sha256=report["sha256"], arrival=report["arrival"])
        edge(item["id"], "group:" + report["group"], "provider")
    for group in record["knowledge"]:
        edge("group:" + group, "claim:" + group, "current_claim")

    for r in data["records"][:EPOCH + 1]:
        epoch, action = r["epoch"], r["action"]
        chosen = "wait" if action < 0 else "ABCD"[action]
        identifier = "decision:" + str(epoch)
        node(identifier, "decision", "d" + str(epoch) + ":" + chosen, epoch=epoch, action=action)
        if epoch:
            edge("decision:" + str(epoch - 1), identifier, "next")
        if action >= 0:
            edge(identifier, "source:" + str(action), "requested")
        event = r["intervention"]
        if event:
            proposal = event.get("proposal") or {}
            label = short_predicate(proposal.get("predicate", "invalid"))
            review = "review:" + str(epoch)
            node(review, "review", "u" + str(epoch) + "\n" + label,
                 epoch=epoch, accepted=event["accepted"], reason=event["reason"],
                 proposed_predicate=proposal.get("predicate"), quote=proposal.get("quote", ""))
            edge(identifier, review, "reviewed")
            report_id = "report:" + proposal.get("report_id", "none")
            if report_id in nodes:
                edge(report_id, review, "proposal_citation")
            for group, claim in record["knowledge"].items():
                if event["accepted"] and claim["accepted_epoch"] == epoch:
                    edge(review, "claim:" + group, "revises")

    node("belief", "belief", "Belief\np=" + f"{record['numeric']['target_probability']:.3f}",
         probability=record["numeric"]["target_probability"])
    for packet in history:
        identifier = "packet:" + packet["id"]
        value = "?" if packet["value"] is None else str(packet["value"])
        node(identifier, "packet", packet["id"] + "=" + value,
             source=packet["source"], acquired=packet["acquired"], arrival=packet["arrival"],
             value=packet["value"])
        edge("source:" + str(packet["source"]), identifier, "measures")
        edge("decision:" + str(packet["requested"]), identifier, "requested")
        edge(identifier, "decision:" + str(packet["arrival"]), "returned")
        if packet["value"] is not None:
            edge(identifier, "belief", "evidence")
        event_label = "s" + str(packet["source"]) + ":" + str(packet["value"])
        if event_label in nodes:
            edge(identifier, event_label, "label")
    for group in record["knowledge"]:
        edge("claim:" + group, "belief", "updates")
    costs = ((1, 1, 0), (2, 1, 0), (3, 2, 0), (4, 2, 1))
    for j, resource in enumerate("EBM"):
        node("resource:" + resource, "resource", resource + "=" + f"{record['budget_before'][j]:g}",
             remaining_before_decision=record["budget_before"][j])
    for source in range(4):
        edge("belief", "action:" + str(source), "scores")
        for j, resource in enumerate("EBM"):
            if costs[source][j]:
                edge("action:" + str(source), "resource:" + resource, "cost", costs[source][j])
    if len(nodes) <= 20:
        raise ValueError("Each requested complex network must contain more than twenty nodes")
    if any(e["source"] not in nodes or e["target"] not in nodes for e in edges):
        raise ValueError("Dangling diagram edge")
    return {"nodes": list(nodes.values()), "edges": edges,
            "epoch": EPOCH, "adaptive_window": base["window"],
            "scope": "Cumulative development provenance and decision ledger, expanded beyond the evaluated actor graph. Options and budget precede the recorded epoch-9 action. No target truth, future packet value or performance loss is rendered.",
            "layout_device": "cuda"}


def layout(graph):
    nodes = graph["nodes"]
    index = {n["id"]: i for i, n in enumerate(nodes)}
    centers = {"source": (-.9, .5), "packet": (-1.7, -.4), "observation": (-2.8, .6),
               "report": (-1.4, 2.1), "provenance": (-.5, 2.5), "annotation": (.7, 1.8),
               "review": (-.2, 1.0), "decision": (0., -2.2), "belief": (.8, .0),
               "action": (2.0, .5), "resource": (3.0, 1.5)}
    anchors = tensor([centers[n["kind"]] for n in nodes])
    generator = torch.Generator(device="cuda").manual_seed(20261127)
    anchors += torch.rand((len(nodes), 2), device="cuda", dtype=torch.float64,
                          generator=generator) * 1.2 - .6
    for i, n in enumerate(nodes):
        if n["kind"] == "decision":
            anchors[i] = tensor([-3.0 + n["epoch"] * 6.0 / EPOCH, -2.8])
        elif n["kind"] == "action":
            anchors[i] = tensor([2.8, 1.7 - n["action"] * 1.05])
        elif n["kind"] == "resource":
            anchors[i] = tensor([4.0, 2.2 - "EBM".index(n["id"][-1]) * 1.5])
    adjacency = torch.zeros((len(nodes), len(nodes)), device="cuda", dtype=torch.float64)
    for e in graph["edges"]:
        i, j = index[e["source"]], index[e["target"]]
        adjacency[i, j] = adjacency[j, i] = min(2., max(.2, abs(e["weight"])))
    pos = anchors.clone()
    for _ in range(240):
        delta = pos[:, None, :] - pos[None, :, :]
        distance = delta.square().sum(-1).clamp_min(.06)
        force = (.022 * delta / distance[:, :, None]
                 - .006 * adjacency[:, :, None] * delta).sum(1)
        pos += .6 * (force + .12 * (anchors - pos))
    if not torch.isfinite(pos).all():
        raise ValueError("Non-finite network layout")
    for n, xy in zip(nodes, pos.tolist()):
        n.update(x=xy[0], y=xy[1])
    graph["layout"] = {"device": str(pos.device), "iterations": 240, "seed": 20261127,
                       "meaning": "Soft typed anchors and force layout; distance and edge layout weights are not probabilities."}


def render(graph, domain):
    nodes = {n["id"]: n for n in graph["nodes"]}
    fig, ax = plt.subplots(figsize=(4.8, 4.1))
    ax.axis("off")
    for e in graph["edges"]:
        a, b = nodes[e["source"]], nodes[e["target"]]
        color, style, width, alpha = EDGE_STYLE.get(e["type"], ("#9BAAB4", "-", .65, .6))
        ax.add_patch(FancyArrowPatch((a["x"], a["y"]), (b["x"], b["y"]),
            arrowstyle="-" if e["type"] in ("observed", "two_step") else "-|>",
            mutation_scale=5.8, shrinkA=4.7, shrinkB=4.7,
            color=color, linestyle=style, linewidth=width, alpha=alpha, zorder=1))
    for n in nodes.values():
        color, marker, size, _ = STYLE[n["kind"]]
        blocked = n["kind"] == "action" and not n["feasible"]
        rejected = n["kind"] == "review" and not n["accepted"]
        ax.scatter(n["x"], n["y"], s=size, c="white" if blocked or rejected else color, marker=marker,
                   edgecolors=color if blocked or rejected else "white",
                   linewidths=1.0 if blocked or rejected else .55, zorder=3)
        small = n["kind"] in ("packet", "decision", "observation")
        ax.annotate(n["label"], (n["x"], n["y"]), xytext=(0, 6), textcoords="offset points",
                    ha="center", va="bottom", fontsize=5.6 if small else 6.0,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": .4, "alpha": .85}, zorder=4)
    ax.margins(x=.1, y=.12)
    ax.set_title(("Synthetic" if domain == "synthetic" else "Native environmental")
                 + " development trace at epoch 9\n"
                 + f"{len(nodes)} nodes · {len(graph['edges'])} typed links · CUDA layout", fontsize=8)
    handles = [Line2D([], [], marker=marker, color="none", markerfacecolor=color,
                      markeredgecolor="white", markersize=5.5, label=label)
               for kind, (color, marker, size, label) in STYLE.items()
               if any(n["kind"] == kind for n in nodes.values())]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False,
               fontsize=5.7, handletextpad=.3, columnspacing=.7, bbox_to_anchor=(.5, -.015))
    fig.tight_layout(rect=(0, .11, 1, 1), pad=.3)
    save(fig, "network_" + domain)


def export_gexf(graph, domain):
    ns, viz = "http://www.gexf.net/1.2draft", "http://www.gexf.net/1.2draft/viz"
    ET.register_namespace("", ns); ET.register_namespace("viz", viz)
    root = ET.Element("{" + ns + "}gexf", version="1.2")
    g = ET.SubElement(root, "{" + ns + "}graph", mode="static", defaultedgetype="directed")
    fields = {"kind": "string", "group": "string", "quote": "string", "confidence": "double",
              "feasible": "boolean", "source": "integer", "epoch": "integer",
              "document_sha256": "string", "description": "string", "probability": "double",
              "arrival": "integer", "expires": "integer", "score": "double", "accepted": "boolean",
              "proposed_predicate": "string", "reason": "string", "value": "integer", "acquired": "integer"}
    attrs = ET.SubElement(g, "{" + ns + "}attributes", {"class": "node"})
    for field, kind in fields.items():
        ET.SubElement(attrs, "{" + ns + "}attribute", id=field, title=field, type=kind)
    attrs = ET.SubElement(g, "{" + ns + "}attributes", {"class": "edge"})
    ET.SubElement(attrs, "{" + ns + "}attribute", id="relation", title="relation", type="string")
    collection = ET.SubElement(g, "{" + ns + "}nodes")
    for n in graph["nodes"]:
        item = ET.SubElement(collection, "{" + ns + "}node", id=n["id"], label=n["label"])
        values = ET.SubElement(item, "{" + ns + "}attvalues")
        for field, kind in fields.items():
            if field in n and n[field] is not None:
                value = str(n[field]).lower() if kind == "boolean" else str(n[field])
                ET.SubElement(values, "{" + ns + "}attvalue", {"for": field, "value": value})
        ET.SubElement(item, "{" + viz + "}position", x=str(n["x"]), y=str(n["y"]), z="0")
        color = STYLE[n["kind"]][0]
        ET.SubElement(item, "{" + viz + "}color", **{c: str(int(color[1 + 2*i:3 + 2*i], 16))
                                                        for i, c in enumerate("rgb")})
    collection = ET.SubElement(g, "{" + ns + "}edges")
    for i, e in enumerate(graph["edges"]):
        item = ET.SubElement(collection, "{" + ns + "}edge", id=str(i), source=e["source"],
                             target=e["target"], weight=str(e["weight"]),
                             type="undirected" if e["type"] in ("observed", "two_step") else "directed")
        values = ET.SubElement(item, "{" + ns + "}attvalues")
        ET.SubElement(values, "{" + ns + "}attvalue", {"for": "relation", "value": e["type"]})
    ET.ElementTree(root).write(ROOT / "figures" / ("network_" + domain + ".gexf"),
                               encoding="utf-8", xml_declaration=True)


def main():
    setup()
    manifest = {"generated_utc": now(), "selection": "First lexicographic Full development identifier; useful-report condition for synthetic, all native development cases. No outcome or performance selection.",
                "scope": "Expanded publication provenance views; not the literal evaluated agent view or a newly tested human interface.",
                "renderer_sha256": digest(Path(__file__).read_bytes()), "figures": {}}
    for domain, tag, condition in SPECS:
        data, path = select_record(tag, condition)
        graph = expanded_graph(data)
        layout(graph); render(graph, domain); export_gexf(graph, domain)
        graph.update(source_run=tag, source_record=str(path.relative_to(ROOT)),
                     source_record_sha256=digest(path.read_bytes()))
        write_json(ROOT / "results" / ("network_" + domain + ".json"), graph)
        manifest["figures"][domain] = {
            "source_run": tag, "source_record": str(path.relative_to(ROOT)),
            "source_record_sha256": graph["source_record_sha256"],
            "node_count": len(graph["nodes"]), "edge_count": len(graph["edges"]),
            "node_types": dict(Counter(n["kind"] for n in graph["nodes"])),
            "edge_types": dict(Counter(e["type"] for e in graph["edges"])),
            "layout_device": graph["layout"]["device"], "epoch": EPOCH,
            "only_arrived_packets": True, "development_only": True,
            "controller_options": data["options"],
            "artifacts": {name: digest((ROOT / name).read_bytes()) for name in (
                "figures/network_" + domain + ".pdf", "figures/network_" + domain + ".gexf",
                "results/network_" + domain + ".json")},
        }
    write_json(ROOT / "results/network_figures.json", manifest)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

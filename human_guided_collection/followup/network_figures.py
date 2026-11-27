"""Cumulative follow-up development networks, selected without outcome criteria."""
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
from study.common import ROOT, digest, tensor, write_json, now
from study.graph import graph_from_history
from analysis.figures import setup, save
from analysis.network_figures import STYLE, EDGE_STYLE
from followup.workbench import decorate_graph

EPOCH = 8


def select_record(domain):
    tag = "followup_dev_grid_" + ("synthetic" if domain == "synthetic" else "real") + "_v5"
    folder = ROOT / "runs" / tag
    configuration = json.loads((folder / "configuration.json").read_text())
    assert configuration["args"]["split"] == "development"
    coefficient = json.loads((ROOT / "followup/selection.json").read_text())["ipv"]
    method = f"auto_ipv_{coefficient:g}"
    rows = json.loads((folder / "summary.json").read_text())
    eligible = [r for r in rows if r["method"] == method and (domain != "synthetic" or r["condition"] == "useful")]
    selected = min(eligible, key=lambda r: r["id"])
    path = folder / (digest([selected["id"], method])[:24] + ".json.gz")
    with gzip.open(path, "rt") as stream: data = json.load(stream)
    return data, path, tag


def expanded_graph(data):
    record = data["records"][EPOCH]
    history = record["observations"]
    assert all(o["arrival"] <= EPOCH for o in history)
    reports = sorted((r for r in data["world"]["reports"] if r["arrival"] <= EPOCH), key=lambda r: (r["arrival"], r["id"]))
    graph = graph_from_history(history, EPOCH)
    for s, description in enumerate(data["world"]["source_names"]):
        graph["nodes"].append(dict(id=f"source:{s}", kind="source", label=description, source=s))
    targets = dict(fault_A=[0,2], fault_B=[1,2], shared_AB=[0,1,2], nominal=[0,1,2,3], world_change=[0,1,3],
                   rain_likely=[2], rain_unlikely=[2], upstream_rising=[0,1], downstream_rising=[3])
    for group, claim in record["knowledge"].items():
        identity = "claim:" + group
        graph["nodes"].append(dict(id=identity, kind="annotation", label=claim["predicate"]))
        graph["edges"].append(dict(source="report:"+claim["report_id"],target=identity,type="cites",weight=1.))
        for s in targets[claim["predicate"]]:
            graph["edges"].append(dict(source=identity,target=f"source:{s}",type="proposed_effect",weight=claim["confidence"]))
    options = [dict(id=s,source="ABCD"[s],score=record["numeric"]["score"][s],feasible=record["numeric"]["feasible"][s]) for s in range(4)]
    graph = decorate_graph(graph,reports,record["knowledge"],options)
    nodes = {n["id"]:n for n in graph["nodes"]}; edges = graph["edges"]
    def node(identity,kind,label,**attrs):
        assert identity not in nodes
        nodes[identity] = dict(id=identity,kind=kind,label=label,**attrs)
    def edge(a,b,kind,weight=1.): edges.append(dict(source=a,target=b,type=kind,weight=weight))
    for n in nodes.values():
        if n["kind"]=="source": n.update(description=n["label"],label="Source "+"ABCD"[n["source"]])
        elif n["kind"]=="observation": n["label"]="event "+"ABCD"[n["source"]]+"="+str(n["value"])
        elif n["kind"]=="annotation": n["label"]=n["predicate"].replace("_"," ")+"\nc="+f"{n['confidence']:.2f}"
        elif n["kind"]=="action": n["label"]="Collect "+"ABCD"[n["action"]]+("" if n["feasible"] else " ×")+"\nS="+f"{n['score']:.3f}"
    for i,group in enumerate(sorted({r["group"] for r in reports})):
        node("group:"+group,"provenance",f"G{i+1}",group=group)
    for i,r in enumerate(reports):
        identity="report:"+r["id"]
        nodes[identity].update(label=f"R{i+1}\narr {r['arrival']}",report_id=r["id"],document_sha256=r["sha256"])
        edge(identity,"group:"+r["group"],"provider")
    for group in record["knowledge"]: edge("group:"+group,"claim:"+group,"current_claim")
    annotations={a["review_epoch"]:a for a in data["annotations"]}
    for r in data["records"][:EPOCH+1]:
        epoch=r["epoch"]; action=r["action"]; identity=f"decision:{epoch}"
        node(identity,"decision",f"d{epoch}:"+("wait" if action<0 else "ABCD"[action]),epoch=epoch,action=action)
        if epoch: edge(f"decision:{epoch-1}",identity,"next")
        if action>=0: edge(identity,f"source:{action}","requested")
        if r["intervention"] is not None:
            event=r["intervention"]; proposal=annotations[epoch].get("proposal") or {}
            passage=proposal.get("passage_record",{}); review=f"review:{epoch}"
            node(review,"review",f"u{epoch}\n"+proposal.get("predicate","no claim").replace("_"," "),epoch=epoch,
                 accepted=event["accepted"],reason=event["reason"],quote=passage.get("text",""),proposed_predicate=proposal.get("predicate"))
            edge(identity,review,"reviewed")
            report_id="report:"+passage.get("report_id","none")
            if report_id in nodes: edge(report_id,review,"proposal_citation")
            for group,claim in record["knowledge"].items():
                if event["accepted"] and claim["accepted_epoch"]==epoch: edge(review,"claim:"+group,"revises")
    node("belief","belief","Belief\np="+f"{record['numeric']['target_probability']:.3f}",probability=record["numeric"]["target_probability"])
    for packet in history:
        identity="packet:"+packet["id"]; value="?" if packet["value"] is None else str(packet["value"])
        node(identity,"packet",packet["id"]+"="+value,**{k:packet[k] for k in ("source","acquired","arrival","value")})
        edge(f"source:{packet['source']}",identity,"measures")
        edge(f"decision:{packet['acquired']}",identity,"requested")
        edge(identity,f"decision:{packet['arrival']}","returned")
        if packet["value"] is not None: edge(identity,"belief","evidence")
        label=f"s{packet['source']}:{packet['value']}"
        if label in nodes: edge(identity,label,"label")
    for group in record["knowledge"]: edge("claim:"+group,"belief","updates")
    costs=((1,1,0),(1,1,0),(1,1,0),(3,2,1))
    before=[v+(costs[record["action"]][i] if record["action"]>=0 else 0) for i,v in enumerate(record["budget_after"])]
    for i,resource in enumerate("EBM"):
        node("resource:"+resource,"resource",resource+"="+f"{before[i]:g}",remaining_before_decision=before[i])
    for s in range(4):
        edge("belief",f"action:{s}","scores")
        for i,resource in enumerate("EBM"):
            if costs[s][i]: edge(f"action:{s}","resource:"+resource,"cost",costs[s][i])
    assert len(nodes)>20 and all(e["source"] in nodes and e["target"] in nodes for e in edges)
    return dict(nodes=list(nodes.values()),edges=edges,epoch=EPOCH,adaptive_window=graph["window"],layout_device="cuda",
                scope="Expanded development provenance ledger at epoch 8, after annotation and before requesting the epoch-8 packet. No target truth or future measurement is shown.")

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
                 + " development trace at epoch 8\n"
                 + f"{len(nodes)} nodes · {len(graph['edges'])} typed links · CUDA layout", fontsize=8)
    handles = [Line2D([], [], marker=marker, color="none", markerfacecolor=color,
                      markeredgecolor="white", markersize=5.5, label=label)
               for kind, (color, marker, size, label) in STYLE.items()
               if any(n["kind"] == kind for n in nodes.values())]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False,
               fontsize=5.7, handletextpad=.3, columnspacing=.7, bbox_to_anchor=(.5, -.015))
    fig.tight_layout(rect=(0, .11, 1, 1), pad=.3)
    save(fig, "network_followup_" + domain)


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
    ET.ElementTree(root).write(ROOT / "figures" / ("network_followup_" + domain + ".gexf"),
                               encoding="utf-8", xml_declaration=True)


def main():
    setup()
    manifest=dict(generated_utc=now(),selection="First lexicographic selected-IPV development identifier; useful reports for synthetic. Selection never uses outcome or loss.",figures={},renderer_sha256=digest(Path(__file__).read_bytes()))
    for domain in ("synthetic","native"):
        data,path,tag=select_record(domain)
        graph=expanded_graph(data);layout(graph);render(graph,domain);export_gexf(graph,domain)
        graph.update(source_run=tag,source_record=str(path.relative_to(ROOT)),source_record_sha256=digest(path.read_bytes()))
        json_name="followup/results/network_"+domain+".json"
        write_json(ROOT/json_name,graph)
        artifacts=["figures/network_followup_"+domain+".pdf","figures/network_followup_"+domain+".gexf",json_name]
        manifest["figures"][domain]=dict(source_run=tag,source_record=graph["source_record"],source_record_sha256=graph["source_record_sha256"],
            node_count=len(graph["nodes"]),edge_count=len(graph["edges"]),node_types=dict(Counter(n["kind"] for n in graph["nodes"])),
            epoch=EPOCH,development_only=True,layout_device=graph["layout"]["device"],spec=data["spec"],
            artifacts={p:digest((ROOT/p).read_bytes()) for p in artifacts})
    write_json(ROOT/"followup/results/network_figures.json",manifest)
    print(json.dumps(manifest,indent=2))

if __name__=="__main__": main()

"""Render a fixed development demonstration from the live CUDA interface.

The synthetic shared-fault demonstration is chosen before held-out outcomes.
It is an illustration of an operator action, not an experimental success case.
"""
import json
from pathlib import Path
import urllib.request
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from analysis.figures import setup, save

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8777"
COLORS = {"source": "#0072B2", "observation": "#8CBACD", "report": "#E69F00",
          "annotation": "#AA66AA", "action": "#009E73"}


def post(path, payload):
    request = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def name(node):
    if node["kind"] == "source": return "Source " + "ABCD"[node["source"]]
    if node["kind"] == "observation": return "ABCD"[node["source"]] + " = " + str(node["value"])
    if node["kind"] == "annotation": return "Shared A/B\npolarity fault"
    return node["label"]


def main():
    state = post("/api/reset", {"domain": "synthetic", "regime": "shared_fault", "condition": "useful"})
    # Fixed operator requests expose three source histories before the report;
    # this demonstration is not an on-policy experimental trajectory.
    for source in (0, 1, 2): state = post("/api/step", {"choice": source})
    report = next(r for r in state["reports"] if r["id"] == "r1")
    quote = report["text"].split(". ", 1)[1]
    state = post("/api/annotate", {"report_id": "r1", "predicate": "shared_AB", "quote": quote,
        "confidence": .7, "select": -1, "reason": "Development illustration: inspect common source dependence."})
    assert state["staged"]["accepted"]
    (ROOT / ".runtime/workbench_figure_state.json").write_text(json.dumps(state, indent=2) + "\n")
    setup()
    fig = plt.figure(figsize=(4.8, 4.1))
    grid = fig.add_gridspec(3, 1, height_ratios=[2.35, .6, 1.05], hspace=.15)
    ax = fig.add_subplot(grid[0]); ax.axis("off")
    nodes = {n["id"]: n for n in state["graph"]["nodes"]}
    for edge in state["graph"]["edges"]:
        if edge["type"] == "two_step": continue
        a, b = nodes[edge["source"]], nodes[edge["target"]]
        color = "#AA66AA" if edge["type"] == "proposed_effect" else "#C38F20" if edge["type"] == "cites" else "#B8C5CD"
        arrow = "-" if edge["type"] == "observed" else "-|>"
        ax.add_patch(FancyArrowPatch((a["x"], a["y"]), (b["x"], b["y"]), arrowstyle=arrow,
            mutation_scale=8, shrinkA=7, shrinkB=7, color=color, lw=1.1, alpha=.85))
    for node in nodes.values():
        ax.scatter(node["x"], node["y"], s=65 if node["kind"] != "observation" else 35,
                   color=COLORS[node["kind"]], edgecolors="white", linewidths=.6, zorder=3)
        ax.annotate(name(node), (node["x"], node["y"]), xytext=(0, 7), textcoords="offset points",
                    ha="center", va="bottom", fontsize=6.5,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": .5, "alpha": .85})
    ax.set_xlim(-3.5, 3.1); ax.set_ylim(-2.5, 2.8)
    ax.set_title("Development workbench: annotation preview at epoch 3", fontsize=8)
    text = fig.add_subplot(grid[1]); text.axis("off")
    text.text(0, .8, "Cited report r1 → shared A/B fault; initial support 0.70", fontsize=7.2, weight="bold")
    text.text(0, .25, "“From epoch 4, a relay fault can invert both indicators together”", fontsize=7)
    table_ax = fig.add_subplot(grid[2]); table_ax.axis("off")
    rows = []
    for option in state["options"]:
        rows.append([option["source"], "yes" if option["feasible"] else "no",
                     f'{option["before_score"]:.4f}', f'{option["score"]:.4f}',
                     " / ".join(str(int(x)) for x in option["cost"])])
    table = table_ax.table(cellText=rows, colLabels=["Source", "Feasible", "Before", "Preview", "E / B / M"],
                           loc="center", cellLoc="center", colWidths=[.15, .18, .2, .2, .27])
    table.auto_set_font_size(False); table.set_fontsize(7); table.scale(1, 1.15)
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor("#D3DCE2"); cell.set_linewidth(.5)
        if row == 0: cell.set_facecolor("#EDF3F7")
        elif state["recommended"] >= 0 and rows[row - 1][0] == "ABCD"[state["recommended"]]:
            cell.set_facecolor("#E8F3ED")
    save(fig, "workbench_network")


if __name__ == "__main__": main()

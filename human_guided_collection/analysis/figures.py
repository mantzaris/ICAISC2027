"""Publication figures from compact CUDA-computed results; rendering only."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
LABELS = {"autonomous": "Autonomous", "rules": "Lexical", "automatic": "Automatic",
          "agentic": "Agentic", "premission": "Pre-mission", "full": "Full",
          "list": "List", "display": "Display", "eig": "Zero term"}
ORDER = list(LABELS)
COLORS = {"full": "#0072B2", "automatic": "#D55E00", "agentic": "#009E73",
          "autonomous": "#555555", "eig": "#CC79A7", "list": "#56B4E9",
          "rules": "#8C6D31", "premission": "#7B6CB2", "display": "#999999"}


def setup():
    OUT.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8,
        "axes.titlesize": 9, "axes.labelsize": 8, "xtick.labelsize": 7,
        "ytick.labelsize": 8, "legend.fontsize": 7, "pdf.fonttype": 42,
        "axes.spines.top": False, "axes.spines.right": False,
        "savefig.bbox": "tight", "savefig.pad_inches": .04})


def save(fig, name):
    fig.savefig(OUT / (name + ".pdf"), metadata={"Creator": "Matplotlib", "Author": ""})
    fig.savefig(OUT / (name + ".png"), dpi=180)
    plt.close(fig)


def workflow():
    fig, ax = plt.subplots(figsize=(4.8, 2.55))
    ax.set_xlim(0, 10); ax.set_ylim(0, 3.6); ax.axis("off")
    boxes = {
        "reports": (.12, 2.25, 2.7, .8, "Available readings\nand report passages", "#FBF0D9"),
        "graph": (3.58, 2.25, 2.7, .8, "Typed network + list\nCUDA event graph", "#DCECF7"),
        "actor": (7.04, 2.25, 2.7, .8, "Operator annotation\nAgent surrogate", "#EDE3F2"),
        "knowledge": (7.04, .3, 2.7, .8, "Bounded knowledge\nCitation, provenance\nand expiry", "#EDE3F2"),
        "collection": (.12, .3, 2.7, .8, "Collection options\nCosts, delay, frontier", "#E0EFE7"),
        "score": (3.58, .3, 2.7, .8, "Full / removed model\nInformation gain\n+ verification", "#FBF0D9"),
    }
    for x, y, w, h, label, color in boxes.values():
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.035,rounding_size=0.08",
                                   facecolor=color, edgecolor="#64748B", linewidth=.8))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=7)
    arrows = [((2.86, 2.65), (3.54, 2.65)), ((6.32, 2.65), (7.0, 2.65)),
              ((8.39, 2.2), (8.39, 1.15)), ((7.0, .7), (6.32, .7)),
              ((3.54, .7), (2.86, .7)), ((1.47, 1.15), (1.47, 2.2)),
              ((4.93, 2.2), (4.93, 1.15))]
    for start, end in arrows:
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=10,
                                     linewidth=.9, color="#475569"))
    ax.text(8.56, 1.67, "preview /\ncommit", ha="left", va="center", fontsize=7, color="#475569")
    ax.text(1.64, 1.67, "request /\nreturn", ha="left", va="center", fontsize=7, color="#475569")
    ax.text(5.1, 1.67, "causal\nhistory", ha="left", va="center", fontsize=7, color="#475569")
    ax.text(5, -.05, "Replay ledger: inputs, proposals, scores, actions and resources",
            ha="center", fontsize=7, color="#475569")
    ax.text(5, 3.4, "Report-grounded intervention and collection loop", ha="center", fontsize=9)
    save(fig, "workflow")


def forest(primary):
    groups = [(["H1_synthetic", "H1_real", "H2_equation"],
               ["Useful synthetic: Full − comparator", "Native: Full − comparator", "Misleading: Full − zero term"],
               "Practical improvement targets"),
              (["G1_irrelevant", "G1_misleading", "G1_genuine_change"],
               ["Irrelevant reports", "Misleading reports", "Genuine process changes"],
               "Protection versus selected comparator")]
    fig, axes = plt.subplots(2, 1, figsize=(4.8, 3.4))
    for ax, (keys, labels, title) in zip(axes, groups):
        for y, key in enumerate(keys):
            row = primary["claims"][key]
            ax.plot([row["lower"], row["upper"]], [y, y], color="#0072B2", lw=1.7)
            ax.plot(row["mean"], y, "o", color="#0072B2", ms=4.5)
            ax.plot(row["threshold"], y, marker="|", color="#D55E00", ms=13, mew=1.7)
        ax.axvline(0, color="#888888", ls=":", lw=.8)
        ax.set_yticks(range(len(keys))); ax.set_yticklabels(labels, fontsize=7)
        ax.invert_yaxis(); ax.set_ylim(2.55, -.55)
        ax.set_title(title); ax.set_xlabel("Paired Brier difference (lower favors Full)")
        ax.grid(axis="x", alpha=.15)
    fig.tight_layout(h_pad=1.2)
    save(fig, "primary_effects")


def losses(primary):
    panels = [("synthetic", "useful", "Useful reports"), ("synthetic", "irrelevant", "Irrelevant reports"),
              ("synthetic", "misleading", "Misleading reports"), ("real", "all", "Native environmental replay")]
    fig, axes = plt.subplots(2, 2, figsize=(4.8, 4.4), sharey=True)
    for ax, (domain, condition, title) in zip(axes.flat, panels):
        rows = primary["tables"][domain][condition]
        for y, method in enumerate(ORDER):
            row = rows[method]
            ax.plot([row["lower"], row["upper"]], [y, y], color=COLORS[method], lw=1.3)
            ax.plot(row["mean"], y, "o", color=COLORS[method], ms=3.5)
        ax.set_yticks(range(len(ORDER))); ax.set_yticklabels([LABELS[m] for m in ORDER])
        ax.set_ylim(len(ORDER) - .4, -.6); ax.set_xlim(left=0)
        ax.set_title(title, fontsize=8); ax.set_xlabel("Terminal Brier score")
        ax.grid(axis="x", alpha=.15)
    fig.tight_layout(w_pad=.8)
    save(fig, "method_losses")


def curves():
    data = {domain: json.loads((ROOT / "results" / ("evaluation_main_" + domain + "_mechanisms.json")).read_text())
            for domain in ("synthetic", "real")}
    panels = [("synthetic", "useful", "Useful reports"), ("synthetic", "irrelevant", "Irrelevant reports"),
              ("synthetic", "misleading", "Misleading reports"), ("real", "native", "Native environmental replay")]
    fig, axes = plt.subplots(2, 2, figsize=(4.8, 3.7))
    for ax, (domain, condition, title) in zip(axes.flat, panels):
        for method in ("full", "automatic", "agentic", "autonomous", "eig"):
            key = method + "/" + condition
            if key not in data[domain]["curves"]:
                candidates = [k for k in data[domain]["curves"] if k.startswith(method + "/")]
                if domain != "real" or len(candidates) != 1:
                    raise ValueError("Missing unambiguous curve " + key)
                key = candidates[0]
            ax.plot(range(12), data[domain]["curves"][key]["brier_by_epoch"],
                    color=COLORS[method], label=LABELS[method], lw=1.3,
                    ls="--" if method == "eig" else "-")
        ax.set_title(title, fontsize=8); ax.set_xlabel("Decision epoch")
        ax.set_xticks([0, 3, 6, 9, 11]); ax.grid(alpha=.15)
    axes[0, 0].set_ylabel("Mean Brier score")
    axes[1, 0].set_ylabel("Mean Brier score")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(.5, -.04))
    fig.tight_layout(rect=(0, .08, 1, 1), w_pad=.8)
    save(fig, "decision_curves")


def controls(secondary):
    labels = {"fixed_window": "Fixed graph window", "no_grouping": "No provenance grouping",
              "no_expiry": "No expiry", "no_cap": "No extra influence cap",
              "constant_reliability": "Constant reliability"}
    fig, axes = plt.subplots(2, 1, figsize=(4.8, 4.0), sharey=True)
    for ax, domain in zip(axes, ("synthetic", "real")):
        for y, name in enumerate(labels):
            row = secondary["runs"]["evaluation_" + name + "_" + domain]["control_minus_main_same_method"]["full"]["all"]
            ax.plot([row["lower"], row["upper"]], [y, y], color="#0072B2", lw=1.5)
            ax.plot(row["mean"], y, "o", color="#0072B2", ms=4)
        ax.set_yticks(range(len(labels))); ax.set_yticklabels(list(labels.values()))
        ax.set_ylim(4.6, -.6); ax.axvline(0, color="#888888", ls=":", lw=.8)
        ax.set_title("Synthetic, all report conditions" if domain == "synthetic" else "Native environmental replay")
        ax.set_xlabel("Control − main setting Brier difference")
        ax.grid(axis="x", alpha=.15)
    fig.tight_layout(w_pad=1.5)
    save(fig, "component_controls")


def main(workflow_only=False, primary_only=False):
    setup(); workflow()
    if workflow_only:
        return
    primary = json.loads((ROOT / "results/primary_analysis.json").read_text())
    if primary_only:
        forest(primary); losses(primary)
        return
    secondary = json.loads((ROOT / "results/secondary_analysis.json").read_text())
    if not secondary["complete"]:
        raise ValueError("Publication figures require all registered controls")
    forest(primary); losses(primary); curves(); controls(secondary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--workflow-only", action="store_true")
    scope.add_argument("--primary-only", action="store_true")
    args = parser.parse_args()
    main(args.workflow_only, args.primary_only)

"""Publication figures and complete tables from saved evidence, never new tests."""
import argparse
import json
import textwrap
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch,FancyBboxPatch
from study.common import ROOT,digest,write_json,now
from analysis.figures import setup,save
from followup.plots import table
from .workbench import Workbench
from .network import gexf,COLORS
from .actors import OPERATIONS

ORDER=("closed_graph","sensor_mixture","all_review","fixed_one","entropy_review","myopic_review","independent_edit","selective_value","structural_oracle")
LABELS=dict(zip(ORDER,("Closed graph","Sensor mixture","Both reviews","Fixed polarity","Uncertainty review","Myopic review","Independent edit","Selective review","Structure oracle*")))


def network_figure(state,domain):
    graph=state["graph"];lookup={n["id"]:n for n in graph["nodes"]}
    fig,ax=plt.subplots(figsize=(5.4,4.4))
    for e in graph["edges"]:
        a,b=lookup[e["source"]],lookup[e["target"]]
        critical=e["type"] in ("cites_exact_passage","supports_edit","compiled_measurement","then_encode")
        model=e["type"] in ("candidate_alias","candidate_polarity","mixture_component")
        color="#ba6b39" if critical else "#9580af" if model else "#bbc8cc"
        patch=FancyArrowPatch((a["x"],a["y"]),(b["x"],b["y"]),arrowstyle="-|>",mutation_scale=4.7,
            linewidth=1.0 if critical else .45,alpha=.9 if critical else .55,color=color,
            linestyle="--" if model else "-",shrinkA=4,shrinkB=4)
        ax.add_patch(patch)
    markers=dict(source="s",report="D",annotation="D",edit="P",model="h",action="^",resource="p",decision="v")
    compact={"target":f"Z: {state['probability']:.2f}","route":"Route B","polarity":"Encode B","energy":"E / BW","time":"Time","effort":"Review cost",
             "r0":"R0 lineage","r1":"R1 polarity","providerr0":"Provider 0","providerr1":"Provider 1"}
    for n in graph["nodes"]:
        identity=n["id"];label=compact.get(identity,n["label"])
        if n["kind"]=="feature":label="X"+identity[-1]
        elif n["kind"]=="source":label="S"+identity[-1]
        elif n["kind"]=="observation":label=identity[-1]+"="+("?" if n["value"] is None else str(n["value"]))
        elif n["kind"]=="action":label=("Get "+"ABCD"[n["action"]] if n["action"]<4 else "Read R"+str(n["action"]-4))
        elif n["kind"]=="annotation":label="Cited inversion" if "complement" in n["label"] else "Cited encoding"
        elif n["kind"]=="decision":label="Decision "+str(n["record"]["tick"])
        elif n["kind"]=="event":label=identity.upper()
        size=65 if n["kind"] in ("source","report","edit","target") else 36
        ax.scatter([n["x"]],[n["y"]],s=size,c=[n["color"]],marker=markers.get(n["kind"],"o"),edgecolors="white",linewidths=.7,zorder=4)
        offset=-.09 if n["x"]>1.5 else .09
        # Only labels move; saved CUDA node coordinates and edges are unchanged.
        dy={"energy":.18,"effort":-.08,"r0":-.09}.get(identity,.02)
        if n["kind"]=="annotation":dy=.12
        ax.text(n["x"]+offset,n["y"]+dy,label,fontsize=6.2,ha="right" if offset<0 else "left",va="center",zorder=5,
            bbox=dict(facecolor="white",edgecolor="none",alpha=.78,pad=.15))
    xs=[n["x"] for n in graph["nodes"]];ys=[n["y"] for n in graph["nodes"]]
    ax.set_xlim(min(xs)-.25,max(xs)+.65);ax.set_ylim(min(ys)-.35,max(ys)+.35);ax.axis("off")
    ax.set_title(("Synthetic development" if domain=="synthetic" else "Wapsipinicon development")+f" · {len(graph['nodes'])} nodes / {len(graph['edges'])} links",loc="left",fontsize=8.2,pad=8)
    handles=[Line2D([],[],marker=shape,linestyle="",color=COLORS[kind],label=label,markersize=5)
        for kind,shape,label in (("source","s","Source"),("report","D","Report / citation"),("model","h","Candidate model"),("action","^","Action"),("resource","p","Resource"))]
    ax.legend(handles=handles,loc="lower center",bbox_to_anchor=(.5,-.05),ncol=3,frameon=False,fontsize=6.2)
    fig.tight_layout();name="network_repair_"+domain;save(fig,name)
    write_json(ROOT/"repair/results"/("network_"+domain+".json"),graph)
    (ROOT/"figures"/(name+".gexf")).write_text(gexf(graph))
    paths=["figures/"+name+ext for ext in (".pdf",".gexf")]+["repair/results/network_"+domain+".json"]
    return dict(node_count=len(graph["nodes"]),edge_count=len(graph["edges"]),development_only=True,
        scenario_id=state["scenario_id"],actions=[r["action"] for r in state["ledger"]],
        artifacts={p:digest((ROOT/p).read_bytes()) for p in paths})


def development():
    figures={}
    for domain in ("synthetic","native"):
        w=Workbench();w.reset("synthetic" if domain=="synthetic" else "semi_native",0)
        w.request(5);report=w.case.reports[1]
        # Exact-text scripted demonstration; neither hidden target nor loss selects it.
        w.annotate(OPERATIONS[1][report["declared_bit"]],report["text"]);w.commit();w.request(1)
        state=w.state();write_json(ROOT/"repair/results"/("network_state_"+domain+".json"),state)
        figures[domain]=network_figure(state,domain)
    write_json(ROOT/"repair/results/network_figures.json",dict(created_utc=now(),figures=figures,
        selection="Development context index 0, fixed structure 1, review polarity then collect B. No target/loss selection.",
        renderer_sha256=digest(Path(__file__).read_bytes())))
    validation=json.loads((ROOT/"repair/results/interface_validation.json").read_text());s=validation["preview"]
    fig=plt.figure(figsize=(4.8,3.15));grid=fig.add_gridspec(2,2,height_ratios=[.9,1.1],width_ratios=[1.18,1.])
    ax=fig.add_subplot(grid[0,0]);ax.axis("off")
    ax.text(0,1,"Cited structural annotation",fontsize=8.2,weight="bold",va="top")
    quote=s["staged"]["quote"]
    ax.text(0,.78,"\n".join(textwrap.wrap(quote,38)),fontsize=6.4,va="top",linespacing=1.25,
            bbox=dict(facecolor="#faf1df",edgecolor="#dfc99e",boxstyle="round,pad=.5"))
    ax=fig.add_subplot(grid[0,1]);x=range(4)
    ax.bar(x,s["model_posterior"],color=["#a9a1ba","#776a99","#a9a1ba","#776a99"],width=.6)
    ax.axhline(.25,color=".5",linestyle="--",linewidth=.7,label="Before review")
    ax.set_xticks(list(x),["M0","M1","M2","M3"]);ax.set_ylim(0,.55);ax.set_ylabel("Graph weight",fontsize=7);ax.tick_params(labelsize=6.5)
    ax.set_title("Competing structures retained",loc="left",fontsize=7.3)
    ax=fig.add_subplot(grid[1,:]);options=[o for o in s["options"] if o["id"]<5]
    for i,o in enumerate(options):
        ax.plot([o["before_loss"],o["loss"]],[i,i],color="#b8c7cd",linewidth=1.2)
        ax.plot(o["before_loss"],i,"o",mfc="white",mec="#78888d",ms=4)
        ax.plot(o["loss"],i,"o",color="#238378",ms=4)
    ax.set_yticks(range(len(options)),[o["label"] for o in options]);ax.invert_yaxis();ax.tick_params(labelsize=6.7)
    ax.set_xlabel("Expected continuation loss + later review cost",fontsize=7)
    ax.set_title(f"Target p remains {s['probability']:.3f}; action values change",loc="left",fontsize=8)
    ax.legend(handles=[Line2D([],[],marker="o",mfc="white",mec="#78888d",linestyle="",label="Abstain after same tick"),
                       Line2D([],[],marker="o",color="#238378",linestyle="",label="Apply cited edit")],frameon=False,fontsize=6.3,loc="lower right")
    ax.grid(axis="x",alpha=.15);fig.tight_layout(h_pad=1.2);save(fig,"repair_workbench")


def results():
    final=json.loads((ROOT/"repair/results/final.json").read_text())
    fig,axes=plt.subplots(2,1,figsize=(4.8,3.3),gridspec_kw=dict(height_ratios=[1.3,1.]))
    quality=[c for c in final["primary"] if c["metric"]=="brier"]
    for i,c in enumerate(quality):
        color="#237f78" if c["classification"]=="supported" else "#b74e3c"
        ci=c["interval"];axes[0].plot([ci["lower"],ci["upper"]],[i,i],color=color,lw=1.5)
        axes[0].plot(ci["mean"],i,"o",color=color,ms=4)
        axes[0].plot(c["threshold"],i,"|",color="#c16c32",ms=12,mew=1.6)
    axes[0].set_yticks(range(3),["Synthetic vs both reviews","Semi-native vs both reviews","Changed synthetic vs sensors"])
    axes[0].invert_yaxis();axes[0].set_xlabel("Paired Brier difference (lower favors selective)")
    axes[0].axvline(0,color=".65",ls=":",lw=.7);axes[0].grid(axis="x",alpha=.15)
    calls=[c for c in final["primary"] if c["metric"]=="review_reduction"]
    for i,c in enumerate(calls):
        ci=c["interval"];axes[1].plot([ci["lower"],ci["upper"]],[i,i],color="#237f78",lw=1.5)
        axes[1].plot(ci["mean"],i,"o",color="#237f78",ms=4)
    axes[1].axvline(.30,color="#c16c32",ls="--",lw=1)
    axes[1].set_yticks(range(2),["Synthetic review savings","Semi-native review savings"])
    axes[1].set_xlim(0,1.05);axes[1].set_ylim(1.5,-.5);axes[1].set_xlabel("Fraction of reviews saved (higher is better)");axes[1].grid(axis="x",alpha=.15)
    fig.tight_layout(h_pad=1.2);save(fig,"repair_primary")
    summary=final["summary"]["repair_primary"]
    rows=[[LABELS[m]]+[f"{summary[d][m][k]:.4f}" if k=="brier" else f"{summary[d][m][k]:.3f}" for d in ("synthetic","semi_native") for k in ("brier","reviews")] for m in ORDER]
    table("repair_losses_table.tex","All primary-model controllers. Brier is terminal mean squared probability error; calls are mean charged reviews. *The oracle is privileged and not a fair operator baseline.",
          "tab:repair-losses",["Controller","S Brier","S calls","N Brier","N calls"],rows,"lrrrr")
    rows=[]
    for c in final["primary"]:
        ci=c["interval"];label={"synthetic_quality":"S quality","semi_native_quality":"N quality","synthetic_review_reduction":"S review savings",
            "semi_native_review_reduction":"N review savings","synthetic_changed_benefit":"S changed benefit"}[c["id"]]
        rows.append([label,f"{ci['mean']:+.5f}",f"$[{ci['lower']:+.5f},{ci['upper']:+.5f}]$",c["classification"].replace("_"," ")])
    table("repair_claims_table.tex","Complete five-target primary family. Two-sided 99\\% cluster intervals; noninferiority threshold +.005, review-reduction threshold .30, and changed-synthetic benefit threshold -.005.",
          "tab:repair-claims",["Target","Estimate","99\\% interval","Decision"],rows,"lrll")
    rows=[]
    for item in final["secondary"]:
        ci=item["interval"]
        rows.append([("Qwen" if item["tag"]=="repair_primary" else "Phi")+" / "+("S" if item["domain"]=="synthetic" else "N"),LABELS[item["reference"]],
            f"{ci['mean']:+.5f}",f"$[{ci['lower']:+.5f},{ci['upper']:+.5f}]$",f"{item['p_holm']:.4f}"])
    lines=[r"\begingroup\small\setlength{\tabcolsep}{3pt}",r"\begin{longtable}{llrrr}",
        r"\caption{All 28 secondary contrasts: selective review minus reference. S/N denote synthetic/semi-native data. Descriptive 95\% intervals and one Holm family of one-sided cluster sign-randomization tests.}\label{tab:repair-secondary}\\",
        r"\toprule Model/domain & Reference & $\Delta$ Brier & 95\% interval & Holm $p$\\\midrule\endfirsthead",
        r"\toprule Model/domain & Reference & $\Delta$ Brier & 95\% interval & Holm $p$\\\midrule\endhead",r"\bottomrule\endfoot"]
    lines += [" & ".join(row)+r"\\" for row in rows]+[r"\end{longtable}",r"\endgroup"]
    (ROOT/"supplement/repair_secondary_table.tex").write_text("\n".join(lines)+"\n")
    rows=[]
    for tag in ("repair_secondary","repair_exact_text","repair_deception_stress"):
        for domain in ("synthetic","semi_native"):
            for m,metrics in final["summary"][tag][domain].items():
                rows.append([tag.removeprefix("repair_").replace("_"," "),"S" if domain=="synthetic" else "N",LABELS[m],f"{metrics['brier']:.5f}",f"{metrics['reviews']:.3f}"])
    table("repair_controls_table.tex","Complete second-model, exact-text and .55-truth stress means. The stress retains the planner's .90 truth assumption and is descriptive.",
          "tab:repair-controls",["Run","Domain","Controller","Brier","Calls"],rows,"lllrr")
    rows=[]
    for subgroup,domains in final["subgroups"]["repair_primary"].items():
        for domain,methods in domains.items():
            for m in ("sensor_mixture","all_review","selective_value"):
                metrics=methods[m];rows.append([subgroup.replace("_"," "),"S" if domain=="synthetic" else "N",LABELS[m],f"{metrics['brier']:.5f}",f"{metrics['reviews']:.3f}"])
    lines=[r"\begingroup\small",r"\begin{longtable}{lllrr}",r"\caption{All prespecified structural/source-utility subgroups for Qwen. Descriptive means, not additional significance tests.}\label{tab:repair-subgroups}\\",
        r"\toprule Subgroup & Domain & Controller & Brier & Calls\\\midrule\endfirsthead",r"\toprule Subgroup & Domain & Controller & Brier & Calls\\\midrule\endhead",r"\bottomrule\endfoot"]
    lines += [" & ".join(row)+r"\\" for row in rows]+[r"\end{longtable}",r"\endgroup"]
    (ROOT/"supplement/repair_subgroups_table.tex").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--development-only",action="store_true");args=parser.parse_args();setup();development()
    if not args.development_only:
        results()
        paths=["figures/network_repair_synthetic.pdf","figures/network_repair_native.pdf","figures/repair_workbench.pdf","figures/repair_primary.pdf"]
        paths += [str(p.relative_to(ROOT)) for p in (ROOT/"supplement").glob("repair_*_table.tex")]
        inputs=["repair/results/final.json","repair/results/interface_validation.json","repair/results/network_figures.json"]
        write_json(ROOT/"repair/results/publication_figures.json",dict(created_utc=now(),script_sha256=digest(Path(__file__).read_bytes()),
            source_artifacts={p:digest((ROOT/p).read_bytes()) for p in inputs},artifacts={p:digest((ROOT/p).read_bytes()) for p in paths}))

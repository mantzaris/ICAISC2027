"""Presentation-only figures and numerical digest from the locked full matrix.

Run on the Pod after analysis.py confirmation. This does not select new tests.
"""
from __future__ import annotations

from collections import defaultdict
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.text import Text
import numpy as np

from operator_models.common import file_hash, now, require_runpod, write_json
from analysis import infer
from study import aggregate, paths, require_lock, PROJECT, csv_write
from report_paper import sync_figure

LABEL={"R":"Rule", "D":"D", "K":"RKD", "P":"P", "canonical_P":"Canonical P",
       "canonical_D":"Canonical D", "override_P":"Adjacent", "project_P":"Controlled P",
       "project_D":"Controlled D", "delay_only_P":"Delay only", "policy_only_P":"Policy only"}
PROFILES=["nominal","novice_slow","careful","low_information","quick","fast_policy"]
PN={"nominal":"Nominal","novice_slow":"Novice/slow","careful":"Careful",
    "low_information":"Low information","quick":"Quick","fast_policy":"Fast/policy"}
PL={**PN,"low_information":"Low info."}
CN={"free192":"Free\n192", "free512":"Free\n512", "atomic":"One\nitem", "cards":"Card", "guarded":"Guard"}
CONDITIONS=list(CN)
COLORS={"P":"#576a8a","D":"#8795b0","override_P":"#d58b31","project_P":"#197c80","project_D":"#7d559b"}
CAPTIONS={
1: "Declared behavior and distribution preservation on fresh confirmation snapshots. (a) Requested versus realized mean decision delay; the adjacent replacement attains the same means as the controlled model. (b) KL divergence from native P, with both controllers evaluated at identical settings. (c) Stale-assignment budget exceedance in applicable states, including component ablations. (d) Joint action-delay entropy by profile. Error bars are 95% whole-world bootstrap intervals. Meeting an analyst specification is not evidence of human validity or a novel optimization principle.",
2: "Scenario analysis on fresh worlds and observed October arrivals. (a) Profile-induced simulated miss-fraction changes relative to nominal, with paired whole-world intervals. (b) Absolute simulated miss fractions for the controlled operator by demand stress. (c) Estimated independent-to-paired variance ratios at equal rollout inventory; ratios above one favor pairing and are descriptive. (d) Observed category-filtered NYC request counts, extracted records and records retained for simulation. Request attributes are observed; decisions, urgency, service and outcomes are synthetic.",
3: "Trace delivery and auditor failures, retaining all five rendering conditions. (a) Eligible-case numerical and two independently judged support rates. (b) Raw-model and executable-check-plus-model corruption detection by error type; false alarms and semantic gates are reported in the text. (c) Invalid delivered renderings and model attempts per selected trace, including retries. (d) Eligible-case support for native and controlled operators, with Wilson intervals. Eligibility does not drive selection or replacement. A failed auditor gate prevents a semantic-improvement headline.",
4: "Interfaces, cost and uncertainty diagnostics. (a) Menu-reordering probability error; exact zeros are displayed at the stated plotting floor. JSON transport and injected faults are separately checked. (b) Five warmed interleaved complete-episode CPU timings, with all blocks shown; offline ledger construction, rendering and auditing are excluded. (c) Coverage in four development-only artificial Bernoulli settings (worlds/draws per endpoint), 400 repetitions each, with binomial Wilson intervals; this is limited validation, not universal coverage. (d) Fresh latency-pair teacher-response error with signed finite-reference correction and studentized whole-world intervals. Negative estimates remain visible. Explicit controls need not preserve teacher fidelity when their targets differ."
}


def readcsv(path):
    with path.open() as stream: rows=list(csv.DictReader(stream))
    for row in rows:
        for key,value in row.items():
            try: row[key]=float(value) if value!="" else None
            except ValueError: pass
    return rows


def world_summary(rows,metric):
    grouped=defaultdict(list)
    for row in rows:
        if row.get(metric) is not None: grouped[row.get("cluster",row.get("cluster_id"))].append(float(row[metric]))
    return infer([np.mean(v) for v in grouped.values()])


def errorbar(ax,x,stats,**kwargs):
    points=np.array([s["estimate"] for s in stats])
    lows=np.array([s["lower"] for s in stats])
    highs=np.array([s["upper"] for s in stats])
    ax.errorbar(x,points,yerr=np.maximum(0,np.array([points-lows,highs-points])),capsize=2.5,**kwargs)


def panel(ax,label,title,ylabel=None):
    ax.set_title(f"({label}) {title}",loc="left",fontweight="bold",pad=9)
    if ylabel: ax.set_ylabel(ylabel)
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y",alpha=.17)
    ax.set_axisbelow(True)


def save(fig,number,output,manifest):
    fig.canvas.draw()
    for suffix in ("pdf","png"):
        fig.savefig(output/f"figure{number}.{suffix}",dpi=180,metadata={"Creator":"RunPod Matplotlib"} if suffix=="pdf" else None)
    sync_figure(f"figure{number}.pdf")
    scale=(122/25.4)/fig.get_size_inches()[0]
    texts=[t for t in fig.findobj(Text) if t.get_visible() and t.get_text()]
    manifest[str(number)]=dict(caption=CAPTIONS[number],width_inches=float(fig.get_size_inches()[0]),
        minimum_printed_text_points=min(t.get_fontsize()*scale for t in texts),
        files={suffix:file_hash(output/f"figure{number}.{suffix}") for suffix in ("pdf","png")},
        axes=[dict(title=a.get_title(loc="left"),xlabel=a.get_xlabel(),ylabel=a.get_ylabel(),
                   xscale=a.get_xscale(),yscale=a.get_yscale(),xlim=list(a.get_xlim()),ylim=list(a.get_ylim()),
                   xticklabels=[t.get_text() for t in a.get_xticklabels()],yticklabels=[t.get_text() for t in a.get_yticklabels()]) for a in fig.axes])
    plt.close(fig)


def main():
    require_runpod()
    lock=require_lock()
    root,results=paths()
    summary=json.loads((results/"confirmation_summary.json").read_text())
    snapshots=json.loads((root/"confirmation_snapshots.json").read_text())
    episodes=json.loads((root/"confirmation_episodes.json").read_text())
    interfaces=json.loads((root/"confirmation_interface.json").read_text())
    precision=readcsv(results/"confirmation_precision.csv")
    audits=readcsv(results/"confirmation_audit_summary.csv")
    audit_operator=readcsv(results/"confirmation_audit_by_operator.csv")
    rendering=json.loads((results/"confirmation_rendering.json").read_text())["conditions"]
    judges={role:json.loads((results/f"confirmation_{role}.json").read_text()) for role in ("auditor_1","auditor_2")}
    data=json.loads((results/"data/data_extension_confirm.json").read_text())
    validation=readcsv(results/"statistics_validation.csv")
    reference=readcsv(results/"reference_summary.csv")
    timing=readcsv(results/"confirmation_timing.csv")
    CAPTIONS[1]+=" Can. means canonical menu; Adj. adjacent replacement; Ctrl. controlled."
    CAPTIONS[2]+=" Heatmap rows are categorical profiles, not a numerical probability axis; arrival ticks are the 12 selected calendar dates."
    counts_by_operator={m:int(next(r["n"] for r in audit_operator if r["judge"]=="auditor_1" and r["condition"]=="cards" and r["operator_method"]==m)) for m in ("P","project_P")}
    CAPTIONS[3]+=f" G/M denote Gemma/Ministral; Card/Guard denote exact cards/guarded selection. Native/controlled eligible counts are {counts_by_operator['P']}/{counts_by_operator['project_P']}. Heatmap rows are categorical error types."
    output=PROJECT/"figures/extension_v2"
    output.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({"font.size":11,"axes.titlesize":11.5,"axes.labelsize":11,"xtick.labelsize":10.5,
        "ytick.labelsize":10.5,"legend.fontsize":10.5,"pdf.fonttype":42,"axes.formatter.useoffset":False})
    manifest={}
    make=lambda:plt.subplots(2,2,figsize=(6.25,6.3),layout="constrained")

    fig,axes=make(); a,b,c,d=axes.flat
    targets=sorted({r["delay_target"] for r in snapshots})
    a.plot([1,7],[1,7],"--",color=".65",label="Requested")
    for method in ("P","project_P"):
        stats=[world_summary([r for r in snapshots if r["method"]==method and r["delay_target"]==target],"delay_mean") for target in targets]
        errorbar(a,targets,stats,fmt="o-",color=COLORS[method],label=LABEL[method])
    panel(a,"a","Timing control","Mean delay (sim. min)")
    a.set_xlabel("Requested mean (sim. min)");a.legend(loc="best")
    methods=["canonical_P","override_P","project_P","project_D"]
    stats=[world_summary([r for r in snapshots if r["method"]==m],"kl_to_native") for m in methods]
    b.bar(range(4),[s["estimate"] for s in stats],color=[".6",COLORS["override_P"],COLORS["project_P"],COLORS["project_D"]])
    errorbar(b,range(4),stats,fmt="none",color="black")
    b.set_xticks(range(4),["Can.\nP","Adj.","Ctrl.\nP","Ctrl.\nD"])
    panel(b,"b","KL distortion","KL to native P (nats)")
    methods=["P","delay_only_P","policy_only_P","project_P"]
    stats=[world_summary([r for r in snapshots if r["method"]==m and r["policy_applicable"]],"stale_exceedance") for m in methods]
    c.bar(range(4),[s["estimate"] for s in stats],color=[COLORS["P"],"#b9743b","#9874a3",COLORS["project_P"]])
    errorbar(c,range(4),stats,fmt="none",color="black")
    c.set_xticks(range(4),["P","Delay\nonly","Policy\nonly","Both"])
    panel(c,"c","Policy ablation","Mean budget exceedance")
    for offset,method in enumerate(("P","override_P","project_P")):
        stats=[world_summary([r for r in snapshots if r["method"]==method and r["profile"]==p],"entropy") for p in PROFILES]
        errorbar(d,np.arange(6)+(offset-1)*.12,stats,fmt="o",color=COLORS[method],label=LABEL[method])
    d.set_xticks(range(6),[PL[p] for p in PROFILES],rotation=55,ha="right")
    panel(d,"d","Joint entropy","Joint entropy (nats)");d.legend(loc="best")
    save(fig,1,output,manifest)

    fig,axes=make();a,b,c,d=axes.flat
    for offset,method in enumerate(("P","override_P","project_P")):
        rows=[next(r for r in precision if r["method"]==method and r["profile"]==p and r["metric"]=="miss_fraction") for p in PROFILES[1:]]
        y=np.arange(5)+(offset-1)*.15
        x=np.array([r["effect_estimate"] for r in rows])
        a.errorbar(x,y,xerr=np.maximum(0,[[r["effect_estimate"]-r["effect_lower"] for r in rows],[r["effect_upper"]-r["effect_estimate"] for r in rows]]),
            fmt="o",capsize=2,color=COLORS[method],label=LABEL[method])
    a.axvline(0,color=".5",ls="--");a.set_yticks(range(5),[PL[p] for p in PROFILES[1:]])
    panel(a,"a","Profile effects");a.set_xlabel("Miss fraction change")
    handles,labels=a.get_legend_handles_labels()
    fig.set_layout_engine("constrained",rect=(0,.07,1,.93))
    fig.legend(handles,["P","Adjacent","Controlled P"],loc="lower center",bbox_to_anchor=(.5,.005),ncol=3)
    stresses=["nominal","burst","slow_service","observed_arrivals"]
    matrix=np.array([[world_summary([r for r in episodes if r["method"]=="project_P" and r["profile"]==p and r["stress"]==s],"miss_fraction")["estimate"] for s in stresses] for p in PROFILES])
    miss_range=[float(matrix.min()),float(matrix.max())]
    im=b.imshow(matrix,cmap="YlOrBr",vmin=0,vmax=1,aspect="auto")
    for i in range(6):
        for j in range(4):b.text(j,i,f"{matrix[i,j]:.2f}",ha="center",va="center",fontsize=10.5,color="white" if matrix[i,j]>.73 else "black")
    b.set_xticks(range(4),["Base","Burst","Slow\nservice","NYC"]);b.set_yticks(range(6),[PL[p] for p in PROFILES])
    panel(b,"b","Miss fractions");b.grid(False)
    for offset,method in enumerate(("P","project_P")):
        ratios=[next(r["variance_ratio"] for r in precision if r["method"]==method and r["profile"]==p and r["metric"]=="miss_fraction") for p in PROFILES[1:]]
        c.bar(np.arange(5)+(offset-.5)*.34,ratios,width=.33,label=LABEL[method],color=COLORS[method])
    c.axhline(1,color="black",ls="--");c.set_yscale("log")
    c.set_xticks(range(5),[PL[p] for p in PROFILES[1:]],rotation=55,ha="right")
    c.set_ylim(.9,7);c.set_yticks([1,2,4,6],["1","2","4","6"]);c.minorticks_off()
    panel(c,"c","Pairing precision","Independent / paired variance")
    days=sorted(data["days"],key=lambda r:r["day"])
    x=np.arange(len(days))
    d.plot(x,[r["population_count"] for r in days],"o-",label="Count",color="#576a8a")
    d.plot(x,[r["downloaded"] for r in days],"s--",label="Extracted",color="#197c80")
    d.plot(x,[min(64,r["downloaded"]) if r["eligible"] else 0 for r in days],"^-",label="Input",color="#d58b31")
    d.set_xticks(x,[r["day"][8:] for r in days],rotation=45)
    d.set_ylim(0,max(r["population_count"] for r in days)*1.7)
    panel(d,"d","Arrivals","Requests per selected day");d.set_xlabel("October 2026 day");d.legend(loc="upper left")
    save(fig,2,output,manifest)

    fig,axes=make();a,b,c,d=axes.flat
    for offset,(role,metric,label,color) in enumerate((("auditor_1","numerical_supported","Numerical",".6"),("auditor_1","success","Gemma","#197c80"),("auditor_2","success","Ministral","#7d559b"))):
        vals=[next(r[metric] for r in audits if r["judge"]==role and r["condition"]==condition) for condition in CONDITIONS]
        a.bar(np.arange(5)+(offset-1)*.24,vals,width=.23,label=label,color=color)
    a.set_xticks(range(5),[CN[k] for k in CONDITIONS],rotation=30,ha="right");a.set_ylim(0,1.7);a.set_yticks([0,.25,.5,.75,1])
    panel(a,"a","Trace support","Supported fraction");a.legend(loc="upper left")
    kinds=["bad_evidence_id","future_evidence","reversed_effect","impossible_assignment","unsupported_number","causal_subject","wrong_units","zero_decisive"]
    matrix=np.array([[judges[role]["by_corruption"][k][metric]/judges[role]["by_corruption"][k]["total"] for role,metric in (("auditor_1","correct"),("auditor_2","correct"),("auditor_1","hybrid_correct"),("auditor_2","hybrid_correct"))] for k in kinds])
    b.imshow(matrix,vmin=0,vmax=1,cmap="Blues",aspect="auto")
    for i in range(8):
        for j in range(4):b.text(j,i,f"{matrix[i,j]:.0%}",ha="center",va="center",fontsize=10.5,color="white" if matrix[i,j]>.6 else "black")
    b.set_xticks(range(4),["G\nraw","M\nraw","G\n+code","M\n+code"])
    b.set_yticks(range(8),["ID","Future","Reversal","Crew","Number","Cause","Units","Zero"])
    calibration_rows=[dict(key=key,label=tick.get_text(),values=matrix[i].tolist()) for i,(key,tick) in enumerate(zip(kinds,b.get_yticklabels()))]
    panel(b,"b","Audit calibration");b.grid(False)
    c.bar(range(5),[rendering[k]["invalid"] for k in CONDITIONS],color="#b9743b",label="Invalid outputs")
    other=c.twinx()
    other.plot(range(5),[rendering[k]["calls"]/rendering[k]["records"] for k in CONDITIONS],"ko--",label="Calls / trace")
    other.set_ylabel("Attempts / trace");other.spines["top"].set_visible(False);other.set_ylim(0,1.8)
    c.set_xticks(range(5),[CN[k] for k in CONDITIONS],rotation=30,ha="right");panel(c,"c","Rendering cost","Invalid outputs (bars)")
    c.set_ylim(0,max(rendering[k]["invalid"] for k in CONDITIONS)*1.2)
    other.set_ylabel("Attempts / trace (line)")
    from operator_models.statistics import wilson
    settings=[("P","free512"),("P",summary["trace"]["selected_condition"]),("project_P","free512"),("project_P",summary["trace"]["selected_condition"])]
    for offset,role in enumerate(("auditor_1","auditor_2")):
        stats=[]
        for operator,condition in settings:
            row=next((r for r in audit_operator if r["judge"]==role and r["operator_method"]==operator and r["condition"]==condition),None)
            stats.append(wilson(round(row["success"]*row["n"]),int(row["n"])) if row else dict(estimate=0,lower=0,upper=0))
        errorbar(d,np.arange(4)+(offset-.5)*.16,stats,fmt="o",color=("#197c80","#7d559b")[offset],label=("Gemma","Ministral")[offset])
    chosen=summary["trace"]["selected_condition"]
    d.set_xticks(range(4),["P\nFree512",f"P\n{chosen}","Ctrl.\nFree512",f"Ctrl.\n{chosen}"]);d.set_ylim(-.03,1.08)
    panel(d,"d","Operator transfer","Supported fraction");d.legend(loc="center",bbox_to_anchor=(.67,.48))
    save(fig,3,output,manifest)
    manifest["3"]["calibration_rows"]=calibration_rows

    fig,axes=make();a,b,c,d=axes.flat
    methods=["R","D","P","canonical_D","canonical_P"]
    vals=[world_summary([r for r in interfaces if r["method"]==m],"reorder_error")["estimate"] for m in methods]
    a.bar(range(5),np.maximum(vals,1e-9),color=[".6",COLORS["D"],COLORS["P"],"#7d559b",COLORS["project_P"]])
    for i,v in enumerate(vals):
        if v==0:a.text(i,2e-9,"0",ha="center",fontsize=10.5)
    a.set_yscale("log");a.set_ylim(8e-10,max(vals)*5)
    a.set_xticks(range(5),["R","D","P","Can.\nD","Can.\nP"])
    panel(a,"a","Menu-order error","Mean max probability error")
    methods=["D","P","override_P","project_P","project_D"]
    for i,m in enumerate(methods):
        vals=[r["seconds"]*1000 for r in timing if r["method"]==m]
        b.scatter(np.full(len(vals),i)+np.linspace(-.1,.1,len(vals)),vals,color=COLORS[m],s=23)
        b.plot([i-.2,i+.2],[np.median(vals)]*2,color="black")
    b.set_xticks(range(5),["D","P","Adj.","Ctrl.\nP","Ctrl.\nD"])
    panel(b,"b","CPU episode cost","Milliseconds per episode")
    settings=sorted({(int(r["worlds"]),int(r["draws_per_endpoint"])) for r in validation})
    for m,label,color in (("nested_plugin","Nested plug-in","#b9743b"),("world_unbiased","Corrected percentile","#576a8a"),("world_studentized","Corrected studentized","#197c80")):
        rows=[next(r for r in validation if r["method"]==m and (r["worlds"],r["draws_per_endpoint"])==s) for s in settings]
        intervals=[wilson(round(r["coverage"]*r["experiments"]),int(r["experiments"])) for r in rows]
        c.errorbar(range(4),[r["coverage"] for r in rows],yerr=np.maximum(0,[[r["estimate"]-r["lower"] for r in intervals],[r["upper"]-r["estimate"] for r in intervals]]),fmt="o-",capsize=2,label=label,color=color)
    c.axhline(.95,ls="--",color=".5");c.set_ylim(-.04,1.03)
    c.set_xticks(range(4),[f"{w}/{n}" for w,n in settings]);c.set_xlabel("Worlds / teacher draws")
    panel(c,"c","Interval coverage","Empirical interval coverage");c.legend(loc="center",fontsize=10.5)
    methods=["D","P","canonical_P","project_P"]
    stats=[next(r for r in reference if r["method"]==m and r["metric"]=="unbiased_error") for m in methods]
    errorbar(d,range(4),stats,fmt="o",color="#197c80")
    d.axhline(0,ls="--",color=".5");d.set_xticks(range(4),["D","P","Can.\nP","Ctrl.\nP"])
    panel(d,"d","Teacher response","Corrected response error")
    save(fig,4,output,manifest)
    write_json(results/"figures.json",dict(timestamp=now(),protocol_hash=lock["protocol_hash"],figures=manifest,
        scope="Descriptive panels use the complete frozen inventory; comparative decisions come only from confirmation_summary.json."))
    if min(r["minimum_printed_text_points"] for r in manifest.values())<8:
        raise RuntimeError("Figure text is below 8 points at 122 mm print width")
    metrics=[]
    for method in sorted({r["method"] for r in snapshots}):
        for metric in ("delay_error","stale_exceedance","entropy","kl_to_native"):
            metrics.append(dict(method=method,metric=metric,**world_summary([r for r in snapshots if r["method"]==method],metric)))
    csv_write(results/"report_snapshot_digest.csv",metrics)
    # Case rule was selected using development, before confirmation outcomes.
    traces=json.loads((root/"confirmation_traces.json").read_text())
    candidates=[r for r in traces if r["stratum"]==lock["selection"]["illustrative_stratum"] and r["operator_method"]=="project_P" and r["record"]["extras"]["ledger"]]
    case=min(candidates,key=lambda r:r["id"]) if candidates else None
    from methods import cards
    illustrative=dict(selection_rule=lock["selection"]["illustrative_rule"],trace_id=case["id"] if case else None,
        stratum=case["stratum"] if case else None,profile=case["profile"] if case else None,
        action=case["record"]["action"] if case else None,delay=case["record"]["delay"] if case else None,
        eligible=case["eligible"] if case else None,explanation=cards(case) if case else None)
    write_json(results/"illustrative_case.json",illustrative)
    all_audits={role:json.loads((root/f"confirmation_{role}.json").read_text()) for role in judges}
    maps={role:{r["id"]:r for r in rows if "condition" in r} for role,rows in all_audits.items()}
    disagreement=[]
    for condition in CONDITIONS:
        left=[r for r in maps["auditor_1"].values() if r["condition"]==condition and r["eligible"]]
        discordant=sum(r["judgement"]!=maps["auditor_2"][r["id"]]["judgement"] for r in left)
        disagreement.append(dict(condition=condition,eligible=len(left),different_verdict_or_issues=discordant))
    csv_write(results/"auditor_disagreement.csv",disagreement)
    facts=dict(timestamp=now(),protocol_hash=lock["protocol_hash"],source_commit=lock["source_commit"],
        historical_days=len(data["days"]),eligible_historical_days=sum(r["eligible"] for r in data["days"]),observed_requests=sum(r["population_count"] for r in data["days"]),
        extracted_requests=data["rows"],simulation_requests=sum(min(64,r["downloaded"]) for r in data["days"] if r["eligible"]),
        snapshot_digest=metrics,timing=timing,rendering=rendering,judges=judges,disagreement=disagreement,controlled_miss_range=miss_range,
        interface_maxima={m:dict(reorder_error=max(r["reorder_error"] for r in interfaces if r["method"]==m),
            transport_error=max(r["transport_error"] for r in interfaces if r["method"]==m))
            for m in ("R","D","P","canonical_D","canonical_P")},
        reference_metadata=json.loads((results/"confirmation_reference.json").read_text()),
        selected_showcases=lock["selection"]["selected_families"],confirmation=summary,illustrative=illustrative)
    write_json(results/"report_facts.json",facts)
    print(json.dumps(dict(figures=4,minimum_printed_points=min(r["minimum_printed_text_points"] for r in manifest.values()),
        episodes=summary["episode_count"],requests=data["rows"],supported=summary["supported"])),flush=True)


if __name__=="__main__":main()

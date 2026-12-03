"""Four empirical figures rebuilt exclusively from committed compact tables."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .analysis import read_table
from .common import file_hash, write_json
from .protocol import project_root, require_test

COLORS=dict(R="#777777",C="#E69F00",D="#0072B2",K="#009E73",BT="#CC79A7",P="#D55E00",P_syn="#56B4E9",shuffle="#80633C",T="#111111",T_split="#111111")
LABELS=dict(R="R",C="C",D="D",K="K",BT="BT",P="P",P_syn="P synthetic",shuffle="Shuffled",T="Reference",T_split="Reference split")
METHODS=("R","C","D","K","BT","P","P_syn","shuffle")


def value(row,key="estimate"):
    return float(row[key]) if row.get(key) not in (None,"") else np.nan


def selected(name,**filters):
    return [r for r in read_table(name) if all(r[k]==str(v) for k,v in filters.items())]


def decorate(ax,letter,title):
    ax.set_title(f"{letter}  {title}",loc="left",fontweight="bold",pad=9)
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(alpha=.16,axis="y")
    ax.set_axisbelow(True)


def points(ax,rows,positions=None,label=None,color=None,horizontal=False):
    positions=np.arange(len(rows)) if positions is None else np.array(positions)
    means=np.array([value(r) for r in rows])
    # Nested reference uncertainty can shift a percentile interval relative to
    # its plug-in estimate; draw the interval independently, not clipped errors.
    lows=np.array([value(r,"lower") for r in rows])
    highs=np.array([value(r,"upper") for r in rows])
    if horizontal:
        ax.hlines(positions,lows,highs,color=color,lw=1.6)
        ax.plot(means,positions,"o",ms=4,color=color,label=label)
    else:
        ax.vlines(positions,lows,highs,color=color,lw=1.4)
        ax.plot(positions,means,"o-",ms=3,color=color,label=label,lw=1)


def figure1(summary):
    fig,axs=plt.subplots(2,2,figsize=(6.1,5.1),layout="constrained")
    a,b,c,d=axs.flat
    for method in ("T","D","K","BT","P","shuffle"):
        rows=sorted(selected("configuration_curves",stratum="S_A",method=method,axis="proficiency"),key=lambda r:value(r,"value"))
        points(a,rows,[value(r,"value") for r in rows],LABELS[method],COLORS[method])
    decorate(a,"A","Response to proficiency")
    a.set(xlabel="Proficiency setting",ylabel="Assignment probability",ylim=(-.03,1.03),xticks=[0,.5,1])
    a.legend(ncol=3,fontsize=8,loc="best",frameon=False,handlelength=1.1,columnspacing=.6)
    for method in ("T","D","K","BT","P"):
        rows=sorted(selected("delay_cdf",stratum="S_A",method=method),key=lambda r:value(r,"delay"))
        points(b,rows,[value(r,"delay") for r in rows],LABELS[method],COLORS[method])
    decorate(b,"B","Delay response: higher latency")
    b.set(xlabel="Delay (simulated minutes)",ylabel="Cumulative probability",ylim=(-.03,1.03),xticks=[1,2,4,8])
    axes=("proficiency","distraction","latency","priority")
    pairs=selected("pair_metrics",stratum="S_A",primary=1)
    matrix=np.array([[np.mean([value(r,"response_error") for r in pairs if r["method"]==m and r["axis"]==axis]) for axis in axes] for m in METHODS])
    im=c.imshow(matrix,aspect="auto",cmap="magma_r")
    c.set(yticks=np.arange(len(METHODS)),yticklabels=[LABELS[m] for m in METHODS],xticks=np.arange(4),xticklabels=["Prof.","Distr.","Latency","Priority"])
    decorate(c,"C","Mean paired response error")
    c.grid(False)
    fig.colorbar(im,ax=c,shrink=.8,label="Weighted squared error")
    rows=[]
    names=[]
    for stratum,hypothesis in (("S_A","H1"),("S_A","Hprev"),("S_B","H1"),("H_A","Hmix")):
        row=selected("contrasts",stratum=stratum,hypothesis=hypothesis,component="response_error")[0]
        rows.append(row)
        names.append(f"{stratum.replace('_',' ')} {hypothesis}")
    points(d,rows,color=COLORS["P"],horizontal=True)
    d.axvline(0,color="#555",ls="--",lw=1)
    d.set(yticks=range(4),yticklabels=names,xlabel="Error contrast vs registered target")
    d.invert_yaxis()
    decorate(d,"D","Improvement targets, 95% intervals")
    return fig


def figure2(summary):
    fig,axs=plt.subplots(3,2,figsize=(6.1,6.8),layout="constrained")
    a,b,c,d,e,f=axs.flat
    tracks=("observed_train","observed_test","generated_mixed")
    track_colors=("#777777","#0072B2","#D55E00")
    names=("Observed train","Observed test","Generated mixed")
    for track,color,name in zip(tracks,track_colors,names):
        rows=sorted(selected("demand_hours",track=track),key=lambda r:value(r,"hour"))
        a.plot([value(r,"hour") for r in rows],[100*value(r,"proportion") for r in rows],color=color,label=name,lw=1.4)
    decorate(a,"A","Recorded / generated arrivals")
    a.set(xlabel="NYC clock hour (before scaling)",ylabel="Share of arrivals (%)",xticks=[0,6,12,18,23])
    a.legend(fontsize=8,frameon=False)
    for i,(track,color,name) in enumerate(zip(tracks,track_colors,names)):
        rows={r["family"]:r for r in selected("demand_families",track=track)}
        b.bar(np.arange(3)+(i-1)*.23,[100*value(rows[x],"proportion") for x in ("drainage","tree","debris")],width=.23,color=color,label=name)
    decorate(b,"B","Observed / generated categories")
    b.set(xticks=range(3),xticklabels=["Drainage","Tree","Debris"],ylabel="Requests (%)")
    for method in ("T","D","P"):
        rows=[]
        for stratum in ("S_A","S_B","H_A"):
            subset=selected("operational_contrasts",stratum=stratum,method=method,profile="novice_slow",metric="miss_profile_effect")
            rows.append(subset[0])
        offset={"T":-.12,"D":0,"P":.12}[method]
        points(c,rows,np.arange(3)+offset,LABELS[method],COLORS[method])
    c.axhline(0,color="#777",lw=.8)
    decorate(c,"C","Simulated novice/slow effect")
    c.set(xticks=range(3),xticklabels=["Synth. A","Synth. B","NYC replay"],ylabel="Change in due-parent miss fraction")
    c.legend(fontsize=8,frameon=False,ncol=3)
    for method in ("D","K","BT","P","P_syn"):
        rows=[selected("fidelity",stratum="H_A",method=method,metric="response_error")[0]]
        points(d,rows,[list(("D","K","BT","P","P_syn")).index(method)],color=COLORS[method])
    decorate(d,"D","Historical response fidelity")
    d.set(xticks=range(5),xticklabels=["D","K","BT","P","P syn"],ylabel="Paired response error")
    for track,color,name in zip(tracks,track_colors,names):
        rows=selected("demand_interarrival_cdf",track=track)
        e.plot([max(.01,value(r,"minutes")) for r in rows],[value(r,"probability") for r in rows],color=color,label=name)
    decorate(e,"E","Inter-arrivals before time scaling")
    e.set(xscale="log",xlabel="Minutes (zero shown at 0.01)",ylabel="Empirical cumulative fraction")
    hmix=summary["Hmix"]
    row=hmix["fidelity_guard"]
    f.axis("off")
    f.set_title("F  Retention and mixed-data guard",loc="left",fontweight="bold",pad=9)
    days=read_table("data_days")
    text=[]
    for split in ("train","development","test"):
        sub=[r for r in days if r["split"]==split]
        text.append(f"{split.capitalize()}: {len(sub)} days; {sum(int(r['downloaded']) for r in sub):,} rows")
        text.append(f"  {sum(int(r['retained_for_simulation']) for r in sub):,} simulated; {sum(int(r['capped']) for r in sub)} capped days")
    text += ["",f"P − P synthetic CE: {row['estimate']:.3f} nats",f"95% interval [{row['lower']:.3f}, {row['upper']:.3f}]", "Guard threshold: +0.05 nats",f"Hmix after Holm: {'supported' if summary['decisions']['Hmix'] else 'not established'}"]
    f.text(0,.98,"\n".join(text),va="top",fontsize=9.5,linespacing=1.5)
    return fig


def figure3(summary):
    fig,axs=plt.subplots(2,2,figsize=(6.1,5.2),layout="constrained")
    a,b,c,d=axs.flat
    rates=selected("audit_rates",stratum="all")
    for row in rates:
        color="#0072B2" if row["judge"]=="auditor_1" else "#D55E00"
        marker="o" if row["condition"]=="ledger" else "x"
        a.scatter(value(row,"coverage"),value(row,"failure"),color=color,marker=marker,s=45)
        a.annotate(f"J{1 if row['judge']=='auditor_1' else 2} {row['condition']}",(value(row,"coverage"),value(row,"failure")),xytext=(4,-12),textcoords="offset points",fontsize=8)
    a.axvline(.8,color="#777",ls="--",lw=.8)
    decorate(a,"A",f"Eligible explanations (n={summary['H2']['eligible']})")
    a.set(xlabel="Coverage",ylabel="Failed-case fraction",xlim=(-.08,1.2),ylim=(-.1,1.15))
    replay=read_table("trace_replay")
    for key,name,color in (("prediction_error","Decision probability","#0072B2"),("ledger_error","Intervention effect","#D55E00")):
        values=np.sort([value(r,key) for r in replay])
        b.plot(np.maximum(values,1e-12),np.arange(1,len(values)+1)/len(values),label=name,color=color)
    b.axvline(1e-5,color="#777",ls="--",lw=1)
    decorate(b,"B","Numerical recomputation")
    b.set(xscale="log",xlabel="Absolute error (zero at $10^{-12}$)",ylabel="Cumulative records",xlim=(1e-13,1e-4))
    b.legend(fontsize=8,frameon=False)
    corruptions=("bad_evidence_id","future_evidence","reversed_effect","impossible_assignment","unsupported_number")
    matrix=[]
    for role in ("auditor_1","auditor_2"):
        calibration=summary["H2"]["calibration"][role]
        matrix.append([calibration["by_corruption"][k]["estimate"] for k in corruptions]+[1-calibration["false_alarm"]["estimate"]])
    c.imshow(matrix,vmin=0,vmax=1,cmap="Blues",aspect="auto")
    for i in range(2):
        for j in range(6):
            c.text(j,i,f"{matrix[i][j]:.0%}",ha="center",va="center",fontsize=8,color="white" if matrix[i][j]>.6 else "black")
    c.set(yticks=[0,1],yticklabels=["Gemma","Ministral"],xticks=range(6),xticklabels=["Bad ID","Future","Sign","Crew","Number","Clean"])
    c.tick_params(axis="x",rotation=40)
    decorate(c,"C","Held-out challenge accuracy")
    c.grid(False)
    rows=read_table("audit_disagreement")
    for i,condition in enumerate(("record","ledger")):
        values=[]
        for stratum in ("S_A","S_B","H_A"):
            group=[r for r in rows if r["condition"]==condition and r["stratum"]==stratum]
            values.append(np.mean([value(r,"semantic_disagreement") for r in group]))
        d.bar(np.arange(3)+(i-.5)*.3,values,width=.3,label=condition,color=("#999999","#D55E00")[i])
    decorate(d,"D","Independent-judge disagreement")
    d.set(xticks=range(3),xticklabels=["Synth. A","Synth. B","NYC replay"],ylabel="Disagreement fraction",ylim=(0,1))
    d.legend(fontsize=8,frameon=False)
    return fig


def figure4(summary):
    fig,axs=plt.subplots(2,2,figsize=(6.1,5.2),layout="constrained")
    a,b,c,d=axs.flat
    costs=summary["costs"]
    for method in (*METHODS,"T"):
        fidelity=selected("fidelity",stratum="S_A",method="T_split" if method=="T" else method,metric="response_error")[0]
        x=1/costs["online_seconds"][method]
        a.scatter(x,value(fidelity),color=COLORS[method],s=28)
        a.vlines(x,value(fidelity,"lower"),value(fidelity,"upper"),color=COLORS[method],lw=1)
        a.annotate("T split" if method=="T" else LABELS[method],(x,value(fidelity)),xytext=(3,4),textcoords="offset points",fontsize=8)
    decorate(a,"A","Online speed / response fidelity")
    a.set(xscale="log",xlabel="Complete episodes / second (batch one)",ylabel="Paired response error")
    rows=read_table("amortization")
    b.plot([value(r,"episodes") for r in rows],[value(r,"direct_seconds")/3600 for r in rows],color=COLORS["T"],label="Direct reference")
    b.plot([value(r,"episodes") for r in rows],[value(r,"proposed_seconds")/3600 for r in rows],color=COLORS["P"],label="Offline + P with ledger")
    decorate(b,"B","Measured compute amortization")
    b.set(xscale="log",yscale="log",xlabel="Ensemble episodes",ylabel="Measured wall-time basis (hours)")
    b.legend(fontsize=8,frameon=False)
    for i,stratum in enumerate(("S_A","S_B")):
        rows=[selected("fidelity",stratum=stratum,method=m,metric="response_error")[0] for m in ("D","K","BT","P","shuffle")]
        points(c,rows,np.arange(5)+(i-.5)*.16,stratum.replace("S_","Adapter "),("#0072B2","#D55E00")[i])
    decorate(c,"C","Transfer to regional adapter")
    c.set(xticks=range(5),xticklabels=["D","K","BT","P","Shuffled"],ylabel="Paired response error")
    c.legend(fontsize=8,frameon=False)
    timing=selected("timing",mode="batch1")
    methods=("T","D","P")
    base=np.zeros(3)
    for key,label,color in (("prediction_seconds","Prediction / request","#0072B2"),("ledger_seconds","Ledger","#D55E00"),("simulation","Simulation / observation","#999999")):
        values=[]
        for method in methods:
            group=[r for r in timing if r["method"]==method]
            if key=="simulation":
                v=np.mean([(value(r,"episode_seconds")-value(r,"prediction_seconds")-value(r,"ledger_seconds"))/value(r,"episodes") for r in group])
            else:
                v=np.mean([value(r,key)/value(r,"episodes") for r in group])
            values.append(max(0,v))
        d.bar(np.arange(3),values,bottom=base,label=label,color=color)
        base+=values
    decorate(d,"D","Complete-episode components")
    d.set(xticks=range(3),xticklabels=["Reference","D","P + ledger"],ylabel="Seconds / episode",yscale="log")
    d.legend(fontsize=8,frameon=False,loc="upper right")
    return fig


def build_figures(config):
    freeze=require_test(config)
    root=project_root()
    summary=json.loads((root/"results/summary.json").read_text())
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10.5,"axes.titlesize":10.5,"axes.labelsize":10,
                         "xtick.labelsize":9,"ytick.labelsize":9,"svg.fonttype":"none","pdf.fonttype":42})
    directory=root/"figures"
    directory.mkdir(exist_ok=True)
    entries=[]
    sources=json.loads((root/"results/manifests/analysis.json").read_text())["tables"]
    for number,make in enumerate((figure1,figure2,figure3,figure4),1):
        fig=make(summary)
        outputs=[]
        for suffix in ("pdf","svg","png"):
            path=directory/f"figure{number}.{suffix}"
            fig.savefig(path,dpi=180,bbox_inches="tight")
            outputs.append(dict(file=str(path.relative_to(root)),sha256=file_hash(path),bytes=path.stat().st_size))
        plt.close(fig)
        entries.append(dict(figure=number,outputs=outputs,source_tables=sources,
                            interpretation="Empirical estimates; error bars are registered cluster percentile intervals unless explicitly described as descriptive curves."))
    write_json(root/"results/manifests/figures.json",dict(protocol_hash=freeze["protocol_hash"],source_commit=freeze["source_commit"],figures=entries))

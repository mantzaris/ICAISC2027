"""Presentation-only print sizing; frozen estimators, data and plot definitions.

Registered from the artificial reporting dry run before empirical analysis:
PDFs are scaled from 6.1 inches to the 4.8-inch LNCS text width. Enforce an
approximately 8-point minimum printed label and show both H2 effect intervals.
No data filtering, estimators, hypotheses or method selections are changed.
"""
import json

from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
from matplotlib.text import Text
import numpy as np
import yaml

from operator_models.common import file_hash,require_runpod,write_json
from operator_models.figures import build_figures, COLORS, METHODS, decorate
from operator_models.analysis import read_table
from operator_models.protocol import project_root

require_runpod()
root=project_root()
summary=json.loads((root/"results/summary.json").read_text())
original_save=Figure.savefig
geometry={}


def presentation_layout(figure, number):
    """Layout repairs after inspecting actual renders; all values are unchanged."""
    if getattr(figure, "_operator_layout_done", False):
        return
    figure._operator_layout_done=True
    axes=figure.axes
    if number==1:
        figure.set_size_inches(6.1,5.5)
        a,b,c,d=axes[:4]
        titles=("Proficiency response", "High-latency delay CDF", "Paired response error", "Target contrasts")
        handles,labels=a.get_legend_handles_labels()
        short={"Reference":"T","Shuffled":"Shuffle"}
        a.legend(handles,[short.get(x,x) for x in labels],ncol=2,loc="upper left",frameon=False,
                 fontsize=10.4,handlelength=.9,columnspacing=.8)
        c.set_yticks(range(8),["R","C","D","K","BT","P","P syn","Shuffle"])
        c.set_xticks(range(4),["Prof.","Distr.","Delay","Priority"],rotation=35,ha="right")
        d.set_xlabel("Error contrast (×10⁻³)\nNested percentiles")
        d.xaxis.set_major_formatter(FuncFormatter(lambda x,_: f"{1000*x:g}"))
    elif number==2:
        figure.set_size_inches(6.1,7.2)
        a,b,c,d,e,f=axes[:6]
        titles=("Arrival timing", "Request categories", "Simulated profile effect", "Historical fidelity", "Inter-arrival distribution", "Sampling and CE guard")
        handles,labels=a.get_legend_handles_labels()
        a.get_legend().remove()
        figure.legend(handles,["Observed train","Observed test","Generated"],loc="outside upper center",
                      ncol=3,fontsize=10.4,frameon=False,handlelength=1,columnspacing=.8)
        a.set_xlabel("NYC hour (before scaling)")
        handles,labels=c.get_legend_handles_labels()
        c.legend(handles,["T" if x=="Reference" else x for x in labels],ncol=3,fontsize=10.4,
                 loc="upper right",frameon=False,handlelength=.8,columnspacing=.6)
        c.set_ylabel("Change in due-parent miss fraction")
        c.yaxis.label.set_wrap(True)
        c.set_ylabel("Change in due-parent\nmiss fraction")
        c.set_xticks(range(3),["A","B","NYC"])
        e.set_ylabel("Cumulative fraction")
        days=read_table("data_days")
        lines=[]
        for split,label in (("train","Train"),("development","Dev."),("test","Test")):
            rows=[r for r in days if r["split"]==split]
            lines += [f"{label}: {len(rows)} d; {sum(int(r['downloaded']) for r in rows):,} records",
                      f"{sum(int(r['retained_for_simulation']) for r in rows):,} kept; {sum(int(r['capped']) for r in rows)} capped",""]
        guard=summary["Hmix"]["fidelity_guard"]
        lines += [f"P − P syn CE: {guard['estimate']:.3f} nats",
                  f"95%: [{guard['lower']:.3f}, {guard['upper']:.3f}]", "Guard: < +0.05 nats",
                  "Hmix: "+("supported" if summary['decisions']['Hmix'] else "not established")]
        f.texts[0].set_text("\n".join(lines))
        f.texts[0].set_linespacing(1.25)
    elif number==3:
        figure.set_size_inches(6.1,5.9)
        a,b,c,d=axes[:4]
        titles=(f"Eligible traces (n={summary['H2']['eligible']})", "Numerical replay", "Challenge accuracy (%)", "Auditor disagreement")
        for text in list(a.texts):
            text.remove()
        rates=[r for r in read_table("audit_rates") if r["stratum"]=="all"]
        seen=set()
        for row in rates:
            xy=(float(row['coverage']),float(row['failure']))
            if row['condition']=='record':
                if xy in seen:
                    continue
                label="Record (both)"
                offset=(14,12)
                seen.add(xy)
            else:
                first=row['judge']=='auditor_1'
                label=("Gemma" if first else "Ministral")+" ledger"
                offset=(28,-42 if first else -15)
            a.annotate(label,xy,xytext=offset,textcoords="offset points",fontsize=10.4,
                       arrowprops=dict(arrowstyle="-",color="#777",lw=.6))
        a.set_ylim(-.05,1.25)
        b.set_ylabel("Cumulative records")
        handles,_=b.get_legend_handles_labels()
        b.legend(handles,["Decision","Intervention"],loc="lower right",fontsize=10.4,frameon=False)
        for text in c.texts:
            text.set_text(text.get_text().replace("%",""))
        c.set_xticks(range(6),["ID","Time","Sign","Crew","Num.","Clean"],rotation=40,ha="right")
        d.set_xticks(range(3),["A","B","NYC"])
    else:
        figure.set_size_inches(6.1,5.6)
        a,b,c,d=axes[:4]
        titles=("Speed and response fidelity", "Compute amortization", "Adapter transfer", "Episode components")
        for text in list(a.texts):
            text.remove()
        labels={"P_syn":"P syn","shuffle":"Shuffle","T":"T split"}
        handles=[Line2D([],[],marker="o",linestyle="none",color=COLORS[m],markersize=3,label=labels.get(m,m)) for m in (*METHODS,"T")]
        a.legend(handles=handles,ncol=3,loc="upper left",fontsize=10.4,frameon=False,
                 handlelength=.6,columnspacing=.7,handletextpad=.3)
        a.set_ylim(0,.082)
        a.set_xlabel("Episodes / second (batch one)")
        b.set_ylabel("Measured compute time (hours)")
        b.legend(loc="lower right",fontsize=10.4,frameon=False,handlelength=1)
        c.set_xticks(range(5),["D","K","BT","P","Shuffle"],rotation=20)
        # Display exactly the existing component heights as unstacked log points.
        # Stacked bars on a log scale obscure component magnitudes.
        components=[[patch.get_height() for patch in container] for container in d.containers]
        d.clear()
        for i,(values,label,color) in enumerate(zip(components,("Prediction","Ledger","Simulation"),("#0072B2","#D55E00","#777777"))):
            d.scatter(np.maximum(values,1e-5),np.arange(3)+(i-1)*.2,label=label,color=color,s=18)
        d.set(xscale="log",yticks=range(3),yticklabels=["T","D","P"],
              xlabel="Seconds / episode\n(log; zero shown at 10⁻⁵)",ylim=(-.5,3.6))
        d.legend(loc="upper center",ncol=1,fontsize=10.4,frameon=False,handlelength=.8,labelspacing=.15)
    for ax,letter,title in zip(axes,"ABCDEF",titles):
        decorate(ax,letter,title)


def save_with_print_sizes(figure,filename,*args,**kwargs):
    number=int(str(filename).split("figure")[-1].split(".")[0])
    presentation_layout(figure,number)
    if "figure3." in str(filename) and not getattr(figure,"_operator_h2_interval_label",False):
        labels=[]
        for role,name in (("auditor_1","Gemma"),("auditor_2","Ministral")):
            result=summary["H2"]["judges"][role]["effect"]
            if result["estimate"] is None:
                labels.append(f"{name}: no eligible cases")
            else:
                labels.append(f"{name}: {result['estimate']:.2f} [{result['lower']:.2f}, {result['upper']:.2f}]")
        figure.suptitle("Ledger − record failure difference (95% interval)\n"+"; ".join(labels),fontsize=10.4)
        figure._operator_h2_interval_label=True
    for text in figure.findobj(Text):
        if text.get_fontsize()<10.4:
            text.set_fontsize(10.4)
    if str(filename).endswith(".pdf"):
        for _ in range(5):
            figure.canvas.draw()
            renderer=figure.canvas.get_renderer()
            width=figure.get_tightbbox(renderer).width+2*float(__import__("matplotlib").rcParams["savefig.pad_inches"])
            visible=[t for t in figure.findobj(Text) if t.get_visible() and t.get_text().strip()]
            printed=min(t.get_fontsize() for t in visible)*(122/25.4)/width
            if printed>=8.19:
                break
            for item in visible:
                item.set_fontsize(item.get_fontsize()*8.22/printed)
        assert printed>=8.0, "Figure labels are below the specified printed minimum"
        geometry[number]=dict(export_width_inches=width,printed_width_inches=122/25.4,
            minimum_printed_text_points=min(t.get_fontsize() for t in visible)*(122/25.4)/width,
            axes=[dict(title=a.get_title(loc="left"),xlabel=a.get_xlabel(),ylabel=a.get_ylabel(),
                       xscale=a.get_xscale(),yscale=a.get_yscale(),xlim=list(a.get_xlim()),ylim=list(a.get_ylim()),
                       xticks=[t.get_text() for t in a.get_xticklabels()],yticks=[t.get_text() for t in a.get_yticklabels()]) for a in figure.axes])
    return original_save(figure,filename,*args,**kwargs)


Figure.savefig=save_with_print_sizes
build_figures(yaml.safe_load((root/"configs/protocol.yaml").read_text()))
path=root/"results/manifests/figures.json"
manifest=json.loads(path.read_text())
manifest["presentation_extension"]=dict(script="scripts/render_print_figures.py",sha256=file_hash(__file__),
    purpose="Print sizing, short labels, uncrowded legends and unstacked timing components; same points, intervals and scientific decisions.",
    timing_note="Zero-valued components appear at 1e-5 seconds, explicitly labeled; no component values were changed.")
manifest["print_geometry"]=geometry
write_json(path,manifest)

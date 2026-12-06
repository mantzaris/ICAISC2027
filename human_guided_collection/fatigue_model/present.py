"""Publication figures and tables from the locked CUDA scenario results."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
METHODS={"all_review":"Always-review","fixed_one":"Fixed-one","entropy_review":"Entropy review",
    "selective_value":"Selective review","sensor_mixture":"Sensor-only"}
COLORS={"all_review":"#6A51A3","fixed_one":"#D55E00","entropy_review":"#009E73",
    "selective_value":"#0072B2","sensor_mixture":"#777777"}
SCENARIOS={"unit_linear":"Unit-cost linear","unit_convex":"Unit-cost convex",
    "high_rejection":"High rejection cost","operations_only":"Operations only"}
REFERENCES=("all_review","fixed_one","entropy_review")


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def save(fig,name):
    output=ROOT/"figures"/(name+".pdf")
    fig.savefig(output,bbox_inches="tight",metadata={"Author":"","Creator":"Matplotlib"})
    with tempfile.TemporaryDirectory(prefix="icaisc-fatigue-fonts-",dir="/tmp") as temporary:
        optimized=Path(temporary)/"figure.pdf"
        subprocess.run(["gs","-q","-sDEVICE=pdfwrite","-dCompatibilityLevel=1.5","-dEmbedAllFonts=true",
            "-dSubsetFonts=true","-dCompressFonts=true","-dNOPAUSE","-dBATCH",
            "-sOutputFile="+str(optimized),str(output)],check=True)
        output.write_bytes(optimized.read_bytes())
    fig.savefig(ROOT/"figures"/(name+".png"),dpi=180,bbox_inches="tight")
    plt.close(fig)


def main():
    r=json.loads((ROOT/"fatigue_model/results/final.json").read_text())
    data={d:json.loads((ROOT/"fatigue_model/results"/("plot_"+d+".json")).read_text()) for d in ("synthetic","semi_native")}
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.titlesize":11,"axes.labelsize":10,
        "axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42,"legend.fontsize":8})
    fig,axes=plt.subplots(1,2,figsize=(7.2,3.4),gridspec_kw={"width_ratios":[1.0,1.15]})
    ax=axes[0];curves=data["synthetic"]["curves"]
    for m,label in METHODS.items():
        v=curves["methods"][m]
        short_label={"all_review":"Both","fixed_one":"Fixed-one","entropy_review":"Entropy",
            "selective_value":"Selective","sensor_mixture":"Sensor-only"}[m]
        ax.plot(curves["cases"],v["mean"],label=short_label,color=COLORS[m],lw=2.1 if m=="selective_value" else 1.4,ls="--" if m=="sensor_mixture" else "-")
        if m in ("selective_value","fixed_one"):
            ax.fill_between(curves["cases"],v["lower"],v["upper"],color=COLORS[m],alpha=.13,lw=0)
    ax.set_title("A  Expected accumulation\nLinear unit-cost scenario",loc="left",fontsize=10)
    ax.set_xlabel("Hypothetical cases processed")
    ax.set_ylabel("Modeled fatigue-related load (a.u.)")
    ax.set_xlim(0,32);ax.set_ylim(bottom=0);ax.set_xticks([0,8,16,24,32])
    ax.legend(loc="upper left",frameon=False,ncol=2,fontsize=8.5,columnspacing=.7,handlelength=1.5)
    ax.grid(alpha=.15)
    ax=axes[1]
    for i,(scenario,label) in enumerate(SCENARIOS.items()):
        for ref,offset,marker in (("all_review",.13,"s"),("fixed_one",-.13,"o")):
            c=next(c for c in r["contrasts"] if c["domain"]=="synthetic" and c["scenario"]==scenario and c["reference"]==ref)
            y=3-i+offset;v=[100*c[k] for k in ("reduction_lower","reduction","reduction_upper")]
            ax.plot([v[0],v[2]],[y,y],color=COLORS[ref],lw=1.8)
            ax.plot(v[1],y,marker=marker,color=COLORS[ref],ms=5,markerfacecolor=COLORS[ref] if c["supported_proxy_reduction"] else "white",
                label=("Both" if ref=="all_review" else "Fixed-one") if i==0 else None)
    ax.axvline(0,color=".35",ls=":",lw=1)
    ax.set_yticks([3,2,1,0]);ax.set_yticklabels(list(SCENARIOS.values()),fontsize=9)
    ax.set_ylim(-1.0,3.55);ax.set_xlim(-22,45)
    ax.set_xlabel("Reduction in modeled load (%)")
    ax.set_title("B  Sensitivity to assumptions",loc="left",fontsize=10)
    ax.legend(loc="lower center",frameon=False,ncol=2,fontsize=8.5,columnspacing=.7,handlelength=1.5)
    ax.grid(axis="x",alpha=.15)
    fig.text(.5,.015,"Conditional model without human calibration; intervals describe task-sample uncertainty.",ha="center",fontsize=9)
    fig.tight_layout(rect=(0,.05,1,1),w_pad=2)
    save(fig,"fatigue_model")

    fig,axes=plt.subplots(1,2,figsize=(9.0,3.8))
    for ax,(domain,title) in zip(axes,(("synthetic","Synthetic"),("semi_native","Semi-native"))):
        p=data[domain]["phase"];a=np.array(p["a"]);c=np.array(p["c"])
        grids=np.array(p["fixed_one_reduction"])*100
        image=ax.pcolormesh(c,a,grids[0],shading="auto",cmap="RdBu",vmin=-30,vmax=30)
        for j,(style,color) in enumerate((("-","#111111"),("--","#111111"),(":","#111111"))):
            if grids[j].min() < 0 < grids[j].max():
                contour=ax.contour(c,a,grids[j],levels=[0],colors=[color],linestyles=[style],linewidths=1.3)
                ax.clabel(contour,fmt={0:"q="+str(p["q"][j])},inline=True,fontsize=8)
        ax.plot(1,1,"*",color="#F0B400",markeredgecolor="#222222",ms=10)
        ax.set_title(title+": reduction vs fixed-one")
        ax.set_xlabel("Cost per rejected interpretation (c)")
        ax.set_ylabel("Cost per 25-word block (a)")
        ax.set_xlim(0,8);ax.set_ylim(0,2)
    colorbar=fig.colorbar(image,ax=axes.ravel().tolist(),fraction=.035,pad=.03)
    colorbar.set_label("Linear proxy reduction (%)",fontsize=9)
    fig.subplots_adjust(left=.08,right=.86,bottom=.22,top=.88,wspace=.37)
    # Put the color bar explicitly outside both axes after the layout adjustment.
    colorbar.ax.set_position([.89,.25,.018,.58])
    fig.text(.48,.055,"b=1; contours mark zero benefit for q=1, 1.5, 2. Star: unit-cost scenario. Colors saturate at ±30%; full numerical grid is retained.",ha="center",fontsize=8)
    save(fig,"fatigue_sensitivity")

    table=[r"\begin{table}[htbp]\centering\small\setlength{\tabcolsep}{4pt}",
        r"\caption{Conditional synthetic fatigue-load reductions (percent, marginal 95\% intervals). Positive favors selective review. These are modeled incremental loads, not human fatigue ratings.}",
        r"\label{tab:fatigue-model}",r"\begin{tabular}{lrrr}\toprule",
        r"Scenario & vs Both & vs Fixed-one & vs Entropy \\\midrule"]
    for scenario,label in SCENARIOS.items():
        vals=[]
        for ref in REFERENCES:
            c=next(c for c in r["contrasts"] if c["domain"]=="synthetic" and c["scenario"]==scenario and c["reference"]==ref)
            vals.append("{:.1f} [{:.1f}, {:.1f}]".format(*[100*c[k] for k in ("reduction","reduction_lower","reduction_upper")]))
        table.append(label+" & "+" & ".join(vals)+r" \\")
    table += [r"\bottomrule\end{tabular}\end{table}"]
    (ROOT/"supplement/fatigue_model_table.tex").write_text("\n".join(table)+"\n")
    full=[r"{\scriptsize\setlength{\tabcolsep}{3pt}",r"\begin{longtable}{llrrr}",
        r"\caption{All 24 conditional-model comparisons. S = synthetic; N = semi-native. Difference is selective minus reference; reduction is a ratio of means. One Holm correction covers all rows. No test measures human fatigue.}\\",
        r"\toprule Scenario & Comparison & Difference & Reduction [95\% interval] & Holm $p$ \\\midrule\endfirsthead",
        r"\toprule Scenario & Comparison & Difference & Reduction [95\% interval] & Holm $p$ \\\midrule\endhead"]
    refnames={"all_review":"Both","fixed_one":"Fixed","entropy_review":"Entropy"}
    for c in r["contrasts"]:
        comparison=("S/" if c["domain"]=="synthetic" else "N/")+refnames[c["reference"]]
        reduction="{:.2f} [{:.2f}, {:.2f}]".format(*[100*c[k] for k in ("reduction","reduction_lower","reduction_upper")])
        full.append(SCENARIOS[c["scenario"]]+" & "+comparison+" & {:.4f} & ".format(c["difference"])+reduction+" & {:.4f}".format(c["p_holm"])+r" \\")
    full += [r"\bottomrule\end{longtable}}"]
    (ROOT/"supplement/fatigue_full_table.tex").write_text("\n".join(full)+"\n")

    report=["# Conditional computational fatigue-load model","",
        "The unit-cost linear model predicts **28.0% less accumulated fatigue-related load than always-review** and **9.8% less than fixed-one review** on synthetic episodes. These are conditional predictions of an uncalibrated proxy, not measured human fatigue reductions.","",
        "![Conditional fatigue-load comparison](../figures/fatigue_model.png)","",
        "## Model and interpretation","",
        "Per episode, effective effort is `E = operations + a × words/25 + b × mode_changes + c × rejected_interpretations`. The load increment is `L = E^q`. Recoverable/persistent states obey `R_next = rho × R + L`, `U_next = U + eta × L`, and `F = R + U`, starting at zero. The illustration uses a=b=c=q=1, rho=.95 and eta=.1 over 32 hypothetical cases. Units are arbitrary; 25 words are a scaling unit, not measured reading time.","",
        "This structure is motivated by [Matthews et al. (2023)](https://doi.org/10.1016/j.cognition.2023.105603), who fitted fatigue models to human ratings and choices. We did not transfer their fitted parameters or validation. A rejected AI interpretation is not an observed human error. No participant ratings, dwell times or physiological signals were collected.","",
        "Expected accumulated load equals mean L multiplied by a common positive accumulation factor. Therefore the percentage differences do not depend on the common retention/persistence parameters or number of cases. The curves illustrate the measured proxy means under the model; they add no independent evidence and do not represent actual human sessions. Adding common pre-existing fatigue changes percentages of total fatigue.","",
        "## All specified scenarios","",
        "| Domain | Scenario | Comparator | Modeled reduction [95% CI] | Holm p |","| --- | --- | --- | ---: | ---: |"]
    for c in r["contrasts"]:
        reduction="{:.2f}% [{:.2f}, {:.2f}]".format(*[100*c[k] for k in ("reduction","reduction_lower","reduction_upper")])
        report.append("| "+c["domain"]+" | "+SCENARIOS[c["scenario"]]+" | "+METHODS[c["reference"]]+" | "+reduction+" | {:.4f} |".format(c["p_holm"]))
    b=r["linear_break_even"]["unit_costs"];conservative=r["linear_break_even"]["operations_only"]
    report += ["","## Where the claim holds and fails","",
        "All 12,915 specified synthetic cost settings have lower mean modeled load than always-review, with reductions from {:.2f}% to {:.2f}%. This statement covers only the declared grid, not all possible human costs and not 12,915 independent experiments.".format(100*r["grid_summary"]["synthetic"]["all_review"]["minimum"],100*r["grid_summary"]["synthetic"]["all_review"]["maximum"]),"",
        "The fixed-one comparison is conditional. With unit linear costs, the modeled reduction is 9.82% [7.84%, 11.80%]. Squaring effort changes the estimate to **2.32% higher load**, with an interval spanning improvement and deterioration. Charging eight operation-equivalents per rejected output produces **13.18% higher load** [9.99%, 16.39%]. Concentrating reviews into demanding cases can therefore remove the average-exposure advantage.","",
        "For the linear model with a=b=1, the break-even rejection cost is **{:.2f} operation-equivalents**, bootstrap interval [{:.2f}, {:.2f}]. This is a boundary to test in a human calibration study, not an estimated cost. Ignoring all reading and switching savings gives a sufficient mean-condition boundary of {:.2f} [{:.2f}, {:.2f}], conditional on the positive base operation cost.".format(b["c_star"],b["lower"],b["upper"],conservative["c_star"],conservative["lower"],conservative["upper"]),"",
        "Semi-native selective review equals sensor-only and requests no reports, so modeled reductions there reflect avoided review effort rather than successful filtering of native reports. Sensor-only also has lower synthetic load, but its Brier loss is .10650 versus .09773 for selective review. Fixed-one has slightly lower mean Brier (.09721). Original decision-quality results and the failed joint primary target remain unchanged.","",
        "The complete 21 × 5 × 41 × 3 grid varies word, switching and rejection costs and the convexity exponent. [Sensitivity figure](../figures/fatigue_sensitivity.pdf). Grid fractions are not probabilities of human benefit. All Phi, exact-text and deception-stress scenario means remain in [final.json](results/final.json); lower load does not repair deception-related predictive harm.","",
        "## Reproducibility","",
        "[Locked model plan](design.md) · [CUDA model](model.py) · [Analysis](analyze.py) · [Publication figure PDF](../figures/fatigue_model.pdf)","",
        "Five hand-derived CUDA checks pass. Computation took {:.2f} seconds on the RTX 6000 Ada. All four input archives match their saved SHA-256 values; original Brier means are preserved within {:.2g}, and all Phi scenario means match exactly. The 24 model comparisons form a separate exploratory family with one Holm correction; confidence intervals describe task-sample uncertainty, not human variability.".format(r["resources"]["seconds"],r["checks"]["original_brier_maximum_error"]),"",
        "This newly requested model analysis follows the completed original study. It does not reset the original deadline, retrain models, change policies, calibrate human fatigue, or alter any previous primary finding.",""]
    (ROOT/"fatigue_model/README.md").write_text("\n".join(report))
    artifacts=["figures/fatigue_model.pdf","figures/fatigue_sensitivity.pdf","supplement/fatigue_model_table.tex",
        "supplement/fatigue_full_table.tex","fatigue_model/README.md"]
    record=dict(created_utc=dt.datetime.now(dt.timezone.utc).isoformat(),script_sha256=sha(Path(__file__)),
        source_hashes={"fatigue_model/results/"+n:sha(ROOT/"fatigue_model/results"/n) for n in ("final.json","plot_synthetic.json","plot_semi_native.json")},
        artifacts={n:sha(ROOT/n) for n in artifacts},font_processing="Ghostscript TrueType subsetting; vector geometry retained")
    (ROOT/"fatigue_model/results/publication.json").write_text(json.dumps(record,indent=2)+"\n")


if __name__=="__main__":main()

"""Render the complete exploratory results; no scientific model computation."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
LABELS = {
    "reviews": "Review requests", "report_words": "Report words",
    "mode_changes": "Mode changes", "rejected_reviews": "Rejected interpretations",
    "misleading_reviews": "Misleading notices", "duplicate_sources": "Duplicate sources",
    "adverse_reports": "Adverse report contributions",
    "review_forecast_movement": "Forecast movement", "operations": "Executed operations",
}
POLICIES = {"sensor_mixture":"Sensor", "all_review":"Both", "fixed_one":"Fixed",
    "entropy_review":"Entropy", "myopic_review":"Myopic", "selective_value":"Selective"}
METRICS = tuple(LABELS)
# Reporting-only precision rule, documented after extraction; raw tests remain intact.
TOLERANCE = 1e-12


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fmt(x, digits=3):
    if abs(x) <= TOLERANCE: return "0"
    if abs(x) < .001: return "{:.5f}".format(x)
    return ("{:."+str(digits)+"f}").format(x)


def tex_number(x):
    if x == 0: return "0"
    if abs(x) < 1e-5:
        base, exponent = "{:.2e}".format(x).split("e")
        return base + r"\!\times\!10^{" + str(int(exponent)) + "}"
    return "{:.5f}".format(x)


def main():
    path = ROOT / "attention_metrics/results/final.json"
    r = json.loads(path.read_text())
    summary = r["summary"]["repair_primary"]
    reported = []
    for c in r["contrasts"]:
        d = dict(c)
        negligible = abs(c["interval"]["mean"]) <= TOLERANCE
        d.update(numerically_negligible=negligible,
            reported_supported_reduction=c["supported_reduction"] and not negligible,
            reported_relative_reduction=(c["mean_reference"]-c["mean_selective"])/c["mean_reference"]
                if abs(c["mean_reference"]) > TOLERANCE else None)
        reported.append(d)
    metadata = dict(created_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        raw_results_sha256=sha(path), tolerance=TOLERANCE,
        reason="Algebraically unchanged forecasts differ by floating-point roundoff (~1e-16). Do not call these attention reductions or divide by near-zero baselines. Reporting rule added after extraction; all 54 raw tests/intervals retained without rerunning or changing the family.",
        raw_supported_reductions=sum(c["supported_reduction"] for c in reported),
        numerically_nonzero_supported_reductions=sum(c["reported_supported_reduction"] for c in reported),
        contrasts=reported)
    (ROOT / "attention_metrics/results/reporting.json").write_text(json.dumps(metadata,indent=2)+"\n")

    lines = [r"\begin{table}[t]", r"\centering\small\setlength{\tabcolsep}{3.5pt}",
        r"\caption{Exploratory attention-demand diagnostics, means per episode. Both = always-review; Fixed = one polarity report. Counts describe scheduled operations, not human experience.}",
        r"\label{tab:attention-demands}", r"\begin{tabular}{lrrrrrr}\toprule",
        r"& \multicolumn{3}{c}{Synthetic} & \multicolumn{3}{c}{Semi-native} \\",
        r"Measure & Both & Fixed & Selective & Both & Fixed & Selective \\\midrule"]
    short = {"rejected_reviews":"Rejected outputs", "adverse_reports":"Adverse contributions"}
    for k in METRICS:
        vals = [summary[d][m][k] for d in ("synthetic","semi_native") for m in ("all_review","fixed_one","selective_value")]
        lines.append(short.get(k,LABELS[k]) + " & " + " & ".join(fmt(v) for v in vals) + r" \\")
    lines += [r"\bottomrule\end{tabular}", r"\end{table}"]
    (ROOT / "supplement/attention_metrics_table.tex").write_text("\n".join(lines)+"\n")

    full = []
    for domain, name in (("synthetic","Synthetic"),("semi_native","Semi-native")):
        full += [r"\begin{table}[htbp]\centering\scriptsize\setlength{\tabcolsep}{3pt}",
            r"\caption{"+name+r" diagnostics for all six matched inference policies. Means per episode; report-conditional rates are ratios of totals.}",
            r"\begin{tabular}{lrrrrrr}\toprule", "Measure & " + " & ".join(POLICIES.values()) + r" \\\midrule"]
        for k in list(METRICS)+["brier","adverse_loss_mass"]:
            label = LABELS.get(k, "Brier loss" if k=="brier" else "Positive deletion loss sum")
            full.append(label + " & " + " & ".join(fmt(summary[domain][m][k],5) for m in POLICIES) + r" \\")
        full.append(r"\midrule")
        for k,label in (("rejected_reviews","Rejected per review"),("misleading_reviews","Misleading per review"),("adverse_reports","Adverse per review")):
            values=[summary[domain][m]["per_review_rates"][k] for m in POLICIES]
            full.append(label + " & " + " & ".join("--" if v is None else fmt(v,5) for v in values) + r" \\")
        full += [r"\bottomrule\end{tabular}\end{table}"]
    (ROOT / "supplement/attention_full_table.tex").write_text("\n".join(full)+"\n")

    controls = []
    for tag,name in (("repair_exact_text","Exact-text control"),("repair_deception_stress","Low-truth stress")):
        controls += [r"\begin{table}[htbp]\centering\scriptsize\setlength{\tabcolsep}{3pt}",
            r"\caption{"+name+r": all available matched controllers. Same calibrated model, no retuning.}",
            r"\begin{tabular}{lrrrrrr}\toprule",
            r"& \multicolumn{3}{c}{Synthetic} & \multicolumn{3}{c}{Semi-native} \\",
            r"Measure & Sensor & Both & Selective & Sensor & Both & Selective \\\midrule"]
        for k in list(METRICS)+["brier"]:
            vals=[r["summary"][tag][d][m][k] for d in ("synthetic","semi_native") for m in ("sensor_mixture","all_review","selective_value")]
            controls.append(LABELS.get(k,"Brier loss")+" & "+" & ".join(fmt(v,5) for v in vals)+r" \\")
        controls += [r"\bottomrule\end{tabular}\end{table}"]
    (ROOT / "supplement/attention_controls_table.tex").write_text("\n".join(controls)+"\n")

    family = [r"{\scriptsize\setlength{\tabcolsep}{3pt}",r"\begin{longtable}{llrrr}",
        r"\caption{All 54 exploratory contrasts: selective minus comparator. S = synthetic; N = semi-native. Intervals are marginal 95\%; one Holm family covers all rows. Percentages use ratios of means. Dashes indicate zero baselines; $\dagger$ denotes roundoff-scale differences, not substantive reductions.}\\",
        r"\toprule Comparison & Measure & Difference [95\% interval] & Reduction & Holm $p$ \\\midrule\endfirsthead",
        r"\toprule Comparison & Measure & Difference [95\% interval] & Reduction & Holm $p$ \\\midrule\endhead"]
    shorter = {"rejected_reviews":"Rejected", "misleading_reviews":"Misleading", "adverse_reports":"Adverse",
        "duplicate_sources":"Duplicate", "review_forecast_movement":"Forecast movement"}
    for c in reported:
        ci=c["interval"]; ratio=c["reported_relative_reduction"]
        s=("S/" if c["domain"]=="synthetic" else "N/")+POLICIES[c["reference"]]
        result="$"+tex_number(ci["mean"])+r"\;["+tex_number(ci["lower"])+","+tex_number(ci["upper"])+"]$"
        if all(abs(ci[n]) <= TOLERANCE for n in ("mean","lower","upper")):
            result = r"$\simeq0$" if ci["mean"] != 0 else r"$0\;[0,0]$"
        percent="--" if ratio is None else "{:.1f}".format(100*ratio)+r"\%"
        mark=r"$\dagger$" if c["numerically_negligible"] and ci["mean"]!=0 else ""
        family.append(s+" & "+shorter.get(c["metric"],LABELS[c["metric"]])+" & "+result+" & "+percent+" & "+fmt(c["p_holm"],4)+mark+r" \\")
    family += [r"\bottomrule\end{longtable}}"]
    (ROOT / "supplement/attention_family_table.tex").write_text("\n".join(family)+"\n")

    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42})
    colors = {"all_review":"#0072B2","fixed_one":"#D55E00","entropy_review":"#009E73"}
    for domain,title in (("synthetic","Synthetic"),("semi_native","Semi-native")):
        fig,axes=plt.subplots(3,3,figsize=(7.2,6.4))
        for ax,k in zip(axes.flat,METRICS):
            for i,ref in enumerate(colors):
                c=next(c for c in reported if c["domain"]==domain and c["metric"]==k and c["reference"]==ref)
                ci=c["interval"]; scale=1000 if k=="review_forecast_movement" else 1
                y=2-i; v=[0 if abs(ci[n]) <= TOLERANCE else ci[n]*scale for n in ("lower","mean","upper")]
                ax.plot([v[0],v[2]],[y,y],color=colors[ref],lw=1.7)
                ax.plot(v[1],y,"o",color=colors[ref],ms=4,markerfacecolor=colors[ref] if c["reported_supported_reduction"] else "white")
            ax.axvline(0,color=".4",lw=.7,ls=":")
            ax.set_yticks([2,1,0]);ax.set_yticklabels(["Both","Fixed","Entropy"])
            ax.set_title(LABELS[k],fontsize=8);ax.set_ylim(-.6,2.6)
            ax.set_xlabel("Difference"+(" × 1,000" if k=="review_forecast_movement" else ""),fontsize=7)
            ax.tick_params(labelsize=7)
        fig.suptitle(title+": selective minus comparator (95% cluster intervals)",fontsize=10)
        fig.text(.5,.01,"Filled: nonzero reduction supported after Holm correction. Lower is not always better; these are not fatigue scores.",ha="center",fontsize=7)
        fig.tight_layout(rect=(0,.035,1,.96),h_pad=1.2,w_pad=.8)
        pdf_path=ROOT/"figures"/("attention_"+domain+".pdf")
        fig.savefig(pdf_path,bbox_inches="tight",metadata={"Author":"","Creator":"Matplotlib"})
        # Older Matplotlib embeds an entire TTF. Subset it without rasterizing
        # the scientific plot, keeping the committed figure well below 100 KB.
        with tempfile.TemporaryDirectory(prefix="icaisc-attention-fonts-",dir="/tmp") as temporary:
            optimized=Path(temporary)/"figure.pdf"
            subprocess.run(["gs","-q","-sDEVICE=pdfwrite","-dCompatibilityLevel=1.5",
                "-dEmbedAllFonts=true","-dSubsetFonts=true","-dCompressFonts=true",
                "-dNOPAUSE","-dBATCH","-sOutputFile="+str(optimized),str(pdf_path)],check=True)
            pdf_path.write_bytes(optimized.read_bytes())
        fig.savefig(ROOT/"figures"/("attention_"+domain+".png"),bbox_inches="tight",dpi=160)
        plt.close(fig)

    # Complete readable report, including all contrasts and conditional rates.
    report = ["# Attention-demand diagnostics from saved traces", "",
        "This exploratory analysis expands attention-focused reporting to nine diagnostics, reusing recorded review/operation counts and deriving additional measures. It measures simulated attention demands, **not reduced human cognitive fatigue**. All 172,944 selected rollouts were analyzed on the RTX 6000 Ada; no fresh model generations or policy rollouts were run.","",
        "## Main findings", "",
        "Selective review reduces text exposure and total operations against both always-review and the stronger fixed-polarity comparator. Its advantages are not uniform: fixed polarity produces fewer rejected interpretations and fewer adverse report contributions; entropy-triggered review has fewer review–collection switches. The full primary experimental claim still fails.", "",
        "| Synthetic metric (per episode) | Always-review | Fixed polarity | Entropy | Selective |", "| --- | ---: | ---: | ---: | ---: |"]
    for k in METRICS:
        report.append("| "+LABELS[k]+" | "+" | ".join(fmt(summary["synthetic"][m][k],5) for m in ("all_review","fixed_one","entropy_review","selective_value"))+" |")
    report += ["", "## All exploratory contrasts", "",
        "Differences are selective minus reference, with marginal 95% paired cluster-bootstrap intervals. Holm adjusts the complete 54-test family. Percentage reductions use ratios of means; no percentage is defined when the reference is zero at numerical precision. Native 28-day sensitivity and all model/control summaries are in [final.json](results/final.json).", "",
        "| Domain/reference | Metric | Difference [95% CI] | Reduction | Holm p |", "| --- | --- | ---: | ---: | ---: |"]
    for c in reported:
        ci=c["interval"];ratio=c["reported_relative_reduction"]
        s=("S/" if c["domain"]=="synthetic" else "N/")+POLICIES[c["reference"]]
        delta="{:.6g} [{:.6g}, {:.6g}]".format(ci["mean"],ci["lower"],ci["upper"])
        reduction="undefined" if ratio is None else "{:.2f}%".format(100*ratio)
        p="{:.5g}".format(c["p_holm"])
        if c["numerically_negligible"] and ci["mean"]!=0:p+=" (roundoff)"
        report.append("| "+s+" | "+LABELS[c["metric"]]+" | "+delta+" | "+reduction+" | "+p+" |")
    report += ["", "## Interpretation and audit", "",
        "Fewer misleading reports mostly reflects fewer reports requested, not a learned truth filter. On synthetic episodes, the misleading fraction per opened report is {:.2%} for selective, {:.2%} for always-review, and {:.2%} for fixed polarity. Lower exposure does not establish better reliability selection.".format(*[summary["synthetic"][m]["per_review_rates"]["misleading_reviews"] for m in ("selective_value","all_review","fixed_one")]), "",
        "Adverse contributions remove one report from the terminal posterior while retaining the realized sensor history and other reports; this is a hindsight diagnostic, not a replanned no-review counterfactual. Beneficial learning can also increase forecast movement. Duplicate-source acquisitions may convey structural information. Repeated requests for the same item are prohibited and zero for every policy, so no reduction in repetition is claimed.", "",
        "Semi-native selective review requests zero reports, matching sensor-only inference: report-exposure diagnostics are zero and operations fall from four to three. This is avoided review cost, not a native fatigue experiment or successful filtering of native reports. The text and faults are controlled, even though measurements and target outcomes are real.", "",
        "Phi reproduces all nine diagnostics exactly for 57,648 matched episode/controller pairs; shared traces and the shared entailment gate prevent treating this as an independent replication. Terminal and intermediate posterior reproduction error is zero; original mean Brier reproduction differs by at most 2.78e-17. The new computation took {:.1f} seconds and peaked at {:.1f} MiB of allocated CUDA memory. Four hand-derived metric checks pass.".format(r["resources"]["seconds"],r["resources"]["peak_cuda_bytes"]/2**20), "",
        "The post-extraction reporting rule treats absolute values at or below 1e-12 as numerical zero for display/interpretation and suppresses ratios with such baselines. Some algebraically unchanged forecasts differ by about 1e-16: raw sign tests detect these machine differences, which are not meaningful behavioral reductions. All raw tests, including these rows, remain in the 54-test family and in the unchanged raw result file; [reporting.json](results/reporting.json) records the rule transparently.","",
        "[Locked exploratory plan](design.md) · [Metric definitions and code](metrics.py) · [Synthetic forest plot](../figures/attention_synthetic.pdf) · [Native forest plot](../figures/attention_semi_native.pdf)","",
        "The original 28-hour study window is closed and unchanged. This additional saved-data analysis follows a new user request on 28 November 2026. It introduces no participants, retraining, held-out rollouts, or display intervention. A sustained participant experiment is still required to measure workload and cognitive fatigue.",""]
    (ROOT/"attention_metrics/README.md").write_text("\n".join(report))
    artifacts=["supplement/attention_metrics_table.tex","supplement/attention_full_table.tex","supplement/attention_controls_table.tex",
        "supplement/attention_family_table.tex","figures/attention_synthetic.pdf","figures/attention_semi_native.pdf",
        "attention_metrics/README.md","attention_metrics/results/reporting.json"]
    manifest=dict(created_utc=dt.datetime.now(dt.timezone.utc).isoformat(),script_sha256=sha(Path(__file__)),
        raw_results_sha256=sha(path),pdf_fonts="Embedded TrueType, subset with Ghostscript; vector geometry retained",
        artifacts={n:sha(ROOT/n) for n in artifacts})
    (ROOT/"attention_metrics/results/publication.json").write_text(json.dumps(manifest,indent=2)+"\n")


if __name__ == "__main__":
    main()

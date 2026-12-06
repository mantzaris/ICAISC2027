"""Publication rendering from already-computed CUDA summaries; no new tests."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from study.common import ROOT, digest, write_json, now
from analysis.figures import setup, save

ORDER = ["sensor_eig", "rules_eig", "auto_eig", "auto_brier", "auto_latent", "auto_contraction",
         "auto_committee", "auto_ipv", "review_ipv", "review_eig", "review_list_ipv", "premission_ipv", "ungated_ipv"]
LABELS = dict(zip(ORDER, ["Sensor EIG", "Lexical EIG", "Shared EIG", "Shared Brier", "Shared latent IG",
    "Shared contraction", "Shared predictive JS", "Shared IPV", "Graph-review IPV", "Graph-review EIG",
    "List-review IPV", "Pre-mission IPV", "Ungated IPV"]))
SHORT = dict(zip(ORDER, ["Sensors", "Lexical", "EIG", "Brier", "Latent IG", "Contraction",
    "Predictive JS", "IPV", "Review IPV", "Review EIG", "List IPV", "Pre-mission", "Ungated"]))
SHORT.update(gold_eig="Exact-text EIG", gold_ipv="Exact-text IPV")


def table(path, caption, label, headers, rows, columns):
    value = "\\begin{table}[t]\n\\caption{" + caption + "}\n\\label{" + label + "}\n\\centering\\small\n"
    value += "\\begin{tabular}{" + columns + "}\n\\toprule\n"
    value += " & ".join(headers) + "\\\\\n\\midrule\n"
    value += "\n".join(" & ".join(row) + "\\\\" for row in rows)
    value += "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n"
    (ROOT / "supplement" / path).write_text(value)


def main():
    folder = ROOT / "followup/results"
    final = json.loads((folder / "final.json").read_text())
    summaries = {key: json.loads((folder / (tag + ".json")).read_text()) for key, tag in (
        ("synthetic", "followup_eval_synthetic"), ("native", "followup_eval_real"),
        ("phi_synthetic", "followup_eval_phi_synthetic"), ("phi_native", "followup_eval_phi_real"))}
    setup()
    fig, axes = plt.subplots(2, 1, figsize=(4.8, 3.25))
    for ax, domain, title in zip(axes, ("synthetic", "real"), ("Synthetic: useful + misleading reports", "Fresh native environmental replay")):
        rows = [r for r in final["primary"] if r["claim"].endswith("_" + domain)]
        for i, row in enumerate(rows):
            ax.plot([row["lower"], row["upper"]], [i, i], color="#0072B2", lw=1.7)
            ax.plot(row["mean"], i, "o", color="#0072B2", ms=4.5)
            ax.plot(-row["margin"], i, "|", color="#D55E00", ms=13, mew=1.6)
        ax.axvline(0, color=".55", ls=":", lw=.8)
        ax.set_yticks(range(len(rows)), ["Shared IPV − shared EIG", "Review IPV − shared IPV"])
        ax.set_ylim(1.55, -.55); ax.set_title(title, loc="left"); ax.grid(axis="x", color=".93")
    axes[-1].set_xlabel("Paired terminal Brier difference (negative favors first method)")
    fig.tight_layout(h_pad=1.3); save(fig, "followup_primary")
    fig, axes = plt.subplots(1, 4, figsize=(8.2, 4.5), sharey=True)
    for ax, domain, condition, title in zip(axes, ("synthetic", "synthetic", "synthetic", "native"),
            ("useful", "misleading", "irrelevant", "all"), ("Useful", "Misleading", "Irrelevant", "Native 2026")):
        for i, method in enumerate(ORDER):
            color = "#D55E00" if method == "auto_ipv" else "#0072B2" if method == "review_ipv" else "#64748B"
            ax.plot(summaries[domain]["means"][method][condition], i, "o", color=color, ms=4.5)
        ax.set_title(title); ax.grid(axis="x", color=".92"); ax.set_xlabel("Mean Brier")
    axes[0].set_yticks(range(len(ORDER)), [LABELS[m] for m in ORDER]); axes[0].invert_yaxis()
    fig.tight_layout(); save(fig, "followup_all_methods")
    rows = [[LABELS[m]] + [f"{summaries['synthetic']['means'][m][c]:.4f}" for c in ("useful", "misleading", "irrelevant")]
            + [f"{summaries['native']['means'][m]['all']:.4f}"] for m in ORDER]
    table("followup_losses_table.tex", "All thirteen follow-up main arms; lower terminal Brier loss is better. Synthetic report conditions share the same latent worlds.",
          "tab:followup-losses", ["Arm", "Useful", "Misleading", "Irrelevant", "Native"], rows, "lrrrr")
    rows = []
    for row in final["primary"]:
        claim = ("Equation" if row["claim"].startswith("equation") else "Review") + (", synthetic" if row["claim"].endswith("synthetic") else ", native")
        status = dict(supported="Supported", margin_ruled_out="Margin ruled out", inconclusive="Inconclusive")[row["status"]]
        rows.append([claim, f"{row['mean']:+.5f}", f"$[{row['lower']:+.5f},{row['upper']:+.5f}]$", status])
    table("followup_claims_table.tex", "Every follow-up primary contrast, with 98.75\\% per-contrast cluster-bootstrap intervals (Bonferroni nominal 95\\% family coverage) and a fixed $-.005$ improvement target.",
          "tab:followup-claims", ["Contrast", "$\\Delta$ Brier", "Interval", "Decision"], rows, "lrll")
    rows = []
    for model, domain in (("Qwen", "synthetic"), ("Phi", "phi_synthetic")):
        for method in ("auto_ipv", "review_ipv", "ungated_ipv"):
            c = summaries[domain]["annotation_counts"][method]
            rows.append([model + " " + LABELS[method], str(c.get("proposed", 0)), str(c.get("semantically_supported_proposals", 0)),
                         str(c.get("unsupported_proposals", 0)), str(c.get("supported_accepted", 0)), str(c.get("unsupported_accepted", 0))])
    table("followup_semantics_table.tex", "Synthetic annotation semantics, including repeated reviews. S/U denotes matching/not matching the report's evaluator predicate and onset, even when the report is deceptive; confidence calibration is not assessed. These are annotation counts, not independent samples.",
          "tab:followup-semantics", ["Model/arm", "Prop.", "S", "U", "Acc. S", "Acc. U"], rows, "lrrrrr")
    # Retain every secondary contrast; these are renderings of frozen analysis,
    # not a selected subset or additional significance tests.
    titles = dict(followup_eval_synthetic="Qwen synthetic (all three report conditions)",
                  followup_eval_real="Qwen native (all cases)",
                  followup_eval_phi_synthetic="Phi synthetic (all three report conditions)",
                  followup_eval_phi_real="Phi native (all cases)",
                  followup_eval_semantic_control="Exact-text synthetic (useful + misleading)")
    lines = [r"\begingroup\small\setlength{\tabcolsep}{3pt}",
             r"\begin{longtable}{llrrl}",
             r"\caption{Every secondary follow-up contrast. Differences are method minus reference; negative favors the first. Intervals are descriptive 95\% paired cluster-bootstrap intervals. One-sided sign-randomization $p$ values are Holm-adjusted across the entire secondary family. EIG, Brier, latent IG, contraction, predictive JS and IPV use shared gated extraction.}\label{tab:followup-secondary}\\",
             r"\toprule Method & Reference & $\Delta$ Brier & 95\% interval & Holm $p$\\\midrule\endfirsthead",
             r"\toprule Method & Reference & $\Delta$ Brier & 95\% interval & Holm $p$\\\midrule\endhead",
             r"\bottomrule\endfoot"]
    current_tag = None
    for row in final["secondary"]:
        if row["tag"] != current_tag:
            current_tag = row["tag"]
            lines.append(r"\multicolumn{5}{l}{\textit{" + titles[current_tag] + r"}}\\")
        lines.append(" & ".join([SHORT[row["method"]], SHORT[row["reference"]], f"{row['mean']:+.5f}",
            f"$[{row['lower']:+.5f},{row['upper']:+.5f}]$", f"{row['holm_p']:.4f}"]) + r"\\")
    lines += [r"\end{longtable}", r"\endgroup"]
    (ROOT / "supplement/followup_secondary_table.tex").write_text("\n".join(lines) + "\n")
    selection = json.loads((ROOT / "followup/selection_details.json").read_text())
    rows = [[dict(ipv="IPV", committee="Predictive JS", contraction="Contraction")[method], f"{item['coefficient']:g}",
             f"{item['domain_means'][0]:.5f}", f"{item['domain_means'][1]:.5f}", f"{item['objective']:.5f}"]
            for method, grid in selection["grids"].items() for item in grid]
    table("followup_selection_table.tex", "Complete development coefficient grids. Selection minimizes the equal-domain mean, using every synthetic report condition. All three selected coefficients are 1; these are development results, not held-out effects.",
          "tab:followup-selection", ["Score", "$\\lambda$", "Synthetic", "Native", "Objective"], rows, "lrrrr")
    rows = [[LABELS[m]] + [f"{summaries['phi_synthetic']['means'][m][c]:.4f}" for c in ("useful", "misleading", "irrelevant")]
            + [f"{summaries['phi_native']['means'][m]['all']:.4f}"]
            for m in ("auto_eig", "auto_ipv", "review_ipv", "ungated_ipv")]
    table("followup_phi_table.tex", "Second-model sensitivity with Phi: four arms on 128 of the same synthetic worlds and all native cases. The DeBERTa gate is unchanged. These are within-model arm comparisons, not an independent dataset replication.",
          "tab:followup-phi", ["Arm", "Useful", "Misleading", "Irrelevant", "Native"], rows, "lrrrr")
    audit = json.loads((folder / "record_audit.json").read_text())
    rows = []
    for tag, label in (("followup_eval_synthetic", "Synthetic: all three report conditions"),
                       ("followup_eval_real", "Native: all eligible cases")):
        rows.append([r"\multicolumn{6}{l}{\textit{" + label + "}}"])
        for method in ORDER:
            item = audit["resource_summaries"][tag][method]
            rows.append([SHORT[method], f"{item['mean_requests']:.2f}", f"{item['mean_post_review_requests']:.2f}"]
                + [f"{value:.2f}" for value in item["mean_spent_energy_bandwidth_emissions"]])
    table("followup_resources_table.tex", "Mean simulated collection use per episode. Later counts requests at epochs 4 or later. E/B/M are energy, bandwidth and emissions in declared model units; they exclude inference, analyst time and physical GPU energy. These are descriptive totals under a common resource envelope, not isolated hardware costs.",
          "tab:followup-resources", ["Arm", "Requests", "Later", "E", "B", "M"], rows, "lrrrrr")
    files = ["figures/followup_primary.pdf", "figures/followup_all_methods.pdf", "figures/followup_workbench.pdf", "supplement/followup_losses_table.tex",
             "supplement/followup_claims_table.tex", "supplement/followup_semantics_table.tex",
             "supplement/followup_secondary_table.tex", "supplement/followup_selection_table.tex", "supplement/followup_phi_table.tex",
             "supplement/followup_resources_table.tex"]
    inputs = ["followup/results/" + name + ".json" for name in ("final", "followup_eval_synthetic",
        "followup_eval_real", "followup_eval_phi_synthetic", "followup_eval_phi_real")]
    inputs += ["followup/selection_details.json", "followup/results/record_audit.json"]
    write_json(folder / "publication_figures.json", dict(generated_utc=now(), source_final_sha256=digest((folder / "final.json").read_bytes()),
        script_sha256=digest(Path(__file__).read_bytes()), source_artifacts={p: digest((ROOT / p).read_bytes()) for p in inputs},
        artifacts={p: digest((ROOT / p).read_bytes()) for p in files},
        workbench_scope="Previously rendered fixed development demonstration; its PDF is retained, not rerun by this result renderer."))


if __name__ == "__main__": main()

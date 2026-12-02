"""Build reviewable prose and claim packets directly from measured summaries."""
import csv
import json
from pathlib import Path

from operator_models.common import now, require_runpod, write_json
from study import PROJECT, paths, require_lock, aggregate, csv_write
from report_figures import CAPTIONS, PN, PROFILES, readcsv
from report_storyboard import PAPER_TITLE
from report_paper import replace_block

DESCRIPTIONS = {
    1: "Four panels compare requested and realized delay, KL distortion, stale-assignment budget exceedance, and action-delay entropy. Both controllers attain the specified mean delays; conditional projection preserves more of the native distribution than adjacent replacement. Component ablations and ordinary-distillation controls remain visible.",
    2: "Four panels show profile-induced changes in simulated misses, absolute miss fractions by demand stress, estimated gains from paired scenarios, and observed, extracted, and retained NYC request counts. Simulated misses remain near ceiling. Observed arrivals are distinguished from synthetic decisions and outcomes.",
    3: "Four panels compare all five rendering conditions using numerical and generative support, corruption detection, invalid renderings and model-call cost, and support by operator. Exact cards cover eligible numerical evidence, while judge disagreement and a failed semantic calibration gate prevent a semantic-improvement conclusion.",
    4: "Four panels show menu-order sensitivity, complete-episode CPU timings, interval coverage on artificial problems, and corrected teacher-response errors. Canonical ordering removes tested menu error. Studentized corrected intervals improve coverage in the four tested settings; explicit controls worsen teacher fidelity. Negative corrected estimates remain shown.",
}


def tex(text):
    return str(text).replace("\\",r"\textbackslash{}").replace("_",r"\_").replace("%",r"\%").replace("&",r"\&").replace("#",r"\#")


def interval(row, digits=3):
    return f"{row['estimate']:.{digits}f} [{row['lower']:.{digits}f}, {row['upper']:.{digits}f}]"


def scientific(value):
    coefficient,exponent=f"{value:.2e}".split("e")
    return f"{float(coefficient):g}\\times10^{{{int(exponent)}}}"


def main():
    require_runpod();lock=require_lock();root,results=paths()
    facts=json.loads((results/"report_facts.json").read_text())
    CAPTIONS.update({int(k):v["caption"] for k,v in json.loads((results/"figures.json").read_text())["figures"].items()})
    summary=facts["confirmation"];judges=facts["judges"];render=facts["rendering"]
    get=lambda m,k:next(r for r in facts["snapshot_digest"] if r["method"]==m and r["metric"]==k)
    precision=readcsv(results/"confirmation_precision.csv")
    reference=readcsv(results/"reference_summary.csv")
    episode_metrics=["miss_fraction","unfinished","policy_violation_rate"]
    episode_means=aggregate(aggregate(readcsv(results/"confirmation_episodes.csv"),["method","cluster"],episode_metrics),["method"],episode_metrics)
    csv_write(results/"report_all_operator_outcomes.csv",episode_means)
    miss=lambda method:next(r["miss_fraction"] for r in episode_means if r["method"]==method)
    q=lambda m,k:next(r for r in reference if r["method"]==m and r["metric"]==k)
    reduction=100*(1-get("project_P","kl_to_native")["estimate"]/get("override_P","kl_to_native")["estimate"])
    eligible=summary["trace"]["eligible"];selected=summary["trace"]["selected_condition"]
    counts={role:judges[role]["conditions"] for role in judges}
    support_text=" and ".join(f"{counts[r][selected]['supported']}/{eligible}" for r in judges)
    baseline_text=" and ".join(f"{counts[r]['free512']['supported']}/{eligible}" for r in judges)
    support_label=lambda k:"supported" if summary["supported"][k] else "not established"
    abstract=(r"\begin{abstract}"+"\n"
        "Configurable synthetic participants can support repeated dispatch exercises and analysis of operator assumptions. "
        "We investigate behavior controls, interface robustness, auditable traces, scenario-pairing precision and uncertainty estimation after preserving an initial study's null fidelity results. "
        f"A development-selected protocol evaluates {summary['episode_count']:,} fresh episodes across synthetic worlds and {facts['historical_days']} October NYC arrival days, with exact replay. "
        f"At matched timing and policy targets, conditional relative-entropy projection changes the learned distribution {reduction:.1f}\\% less than adjacent-delay replacement (mean KL comparison). "
        f"Canonical ordering removes tested menu-order error and the interface rejects {summary['integration']['detected']:,}/{summary['integration']['faults']:,} injected faults. "
        f"Exact evidence cards deliver numerical support for {eligible}/{eligible} eligible traces; semantic superiority is {support_label('trace_delivery')}. "
        "Independent generative auditors retain calibration failures and disagreement. Controls reduce teacher agreement and service misses remain near ceiling. A finite-reference correction improves interval coverage on declared artificial problems. "
        "These results support scoped capabilities for synthetic scenario exercises, not human behavioral validity, trainee learning gains, or a new optimization principle.\n"
        r"\keywords{Configurable operators \and Generative distillation \and Simulation \and Auditable traces}"+"\n"+r"\end{abstract}"+"\n")
    replace_block("ABSTRACT",abstract)
    parts=[]
    parts.append(f"The frozen confirmation completed {summary['episode_count']:,} episodes, all exactly replayed, over {24+facts['eligible_historical_days']} independent worlds/days (24 synthetic worlds shared by A/B and {facts['eligible_historical_days']} eligible historical days). "
        f"The October extraction retained {facts['extracted_requests']:,} observed records from {facts['observed_requests']:,} category-filtered requests; {facts['simulation_requests']:,} records entered the thinned scenarios. "
        "All three frozen comparisons are reported in Table~\\ref{tab:capabilities}, including the trace comparison that did not qualify as a development showcase.\n")
    parts.append(r"\begin{table}[t]\centering\small"+"\n"+r"\caption{Frozen fresh comparisons. Effects are first minus comparator; negative favors the first method. Intervals cluster by world/day. Trace rows share one Holm family and require both judges' calibration.}\label{tab:capabilities}"+"\n"+
        r"\begin{tabular}{p{.37\linewidth}p{.31\linewidth}p{.20\linewidth}}\toprule Comparison & Effect [95\% interval] & Decision\\\midrule"+"\n")
    parts.append(f"Control vs adjacent: KL (nats) & {interval(summary['configuration_comparison'])} & {support_label('configuration_control')}\\\\\n")
    parts.append(f"Canonical vs native P: order error & {interval(summary['interface_comparison'])} & {support_label('interface_repeatability')}\\\\\n")
    for role,name in (("auditor_1","Gemma"),("auditor_2","Ministral")):
        parts.append(f"Cards vs free512: failure ({name}) & {interval(summary['trace_comparisons'][role])} & {support_label('trace_delivery')}\\\\\n")
    parts.append(r"\bottomrule\end{tabular}\end{table}"+"\n")
    pvals=summary["holm_adjusted_p"]
    parts.append(f"Holm-adjusted one-sided $p$-values are {pvals['configuration_control']:.4f}, {pvals['interface_repeatability']:.4f} and {pvals['trace_delivery']:.4f} for control, interface and trace families, respectively. "
        "The trace decision also incorporates the independent calibration gates; a small comparative $p$-value alone is insufficient.\n")
    parts.append(r"\subsection{Behavior Control and Scenario Consequences}"+"\n")
    parts.append(f"The controlled P model's maximum requested-delay error is ${scientific(summary['controls']['maximum_delay_error'])}$ simulated minutes and its maximum soft-policy exceedance is ${scientific(summary['controls']['maximum_policy_exceedance'])}$. "
        "These numerical conformance results follow the declared constraints. The stronger empirical question is their cost relative to a transparent exact-target alternative. "
        f"Mean KL to native P is {get('project_P','kl_to_native')['estimate']:.3f} for projection versus {get('override_P','kl_to_native')['estimate']:.3f} for adjacent replacement ({reduction:.1f}\\% less distortion). "
        f"Joint entropy is {get('project_P','entropy')['estimate']:.3f} versus {get('override_P','entropy')['estimate']:.3f} nats. "
        f"The D-based controller also attains the targets (mean delay error ${scientific(get('project_D','delay_error')['estimate'])}$); the capability does not require the proposed P loss. "
        "Component ablations and native comparators remain in Fig.~\\ref{fig:cap1} and the full matrix.\n")
    parts.append(figure(1))
    parts.append("Figure~\\ref{fig:cap2} separates configurable actor behavior from municipal outcomes. The scenario-change table retains every nonnominal confirmation profile. "
        f"Controlled miss fractions range from {facts['controlled_miss_range'][0]:.3f} to {facts['controlled_miss_range'][1]:.3f} across these profile/stress means, producing a strong ceiling effect. No municipal service improvement is established. "
        f"Pooling the frozen profiles gives mean misses {miss('R'):.3f} for rule R, {miss('D'):.3f} for D, {miss('P'):.3f} for P and {miss('project_P'):.3f} for controlled P; the generative models are not service-optimal comparators. "
        "Pairing variance ratios describe estimated precision at equal inventory, not guaranteed efficiency in every future scenario.\n")
    parts.append(r"\begin{table}[t]\centering\small\caption{Controlled-P scenario contrasts against nominal, including all selected profiles. Miss changes and intervals use worlds/days; variance ratios estimate independent over paired variance.}\label{tab:scenarios}"+"\n"+
        r"\begin{tabular}{lll}\toprule Profile & Miss change [95\% interval] & Variance ratio\\\midrule"+"\n")
    for profile in PROFILES[1:]:
        r=next(r for r in precision if r["method"]=="project_P" and r["profile"]==profile and r["metric"]=="miss_fraction")
        parts.append(f"{PN[profile]} & {r['effect_estimate']:+.3f} [{r['effect_lower']:+.3f}, {r['effect_upper']:+.3f}] & {r['variance_ratio']:.2f}\\\\\n")
    parts.append(r"\bottomrule\end{tabular}\end{table}"+"\n"+figure(2))
    parts.append(r"\subsection{Trace Delivery and Disagreement}"+"\n")
    parts.append(f"Of 120 hash-selected native/controlled traces, {eligible} meet the directional eligibility threshold. "
        f"Exact cards cover all {eligible} with numerically supported fields, using zero rendering-model calls. The two auditors support {support_text} card cases, compared with {baseline_text} for free512. "
        f"The short renderer produces {render['free192']['invalid']}/120 invalid delivered outputs; free512 produces {render['free512']['invalid']}/120. "
        f"Guarded selection invokes its declared fallback {render['guarded']['fallback']}/120 times. "
        "Figure~\\ref{fig:cap3} retains all five conditions, operator-specific transfer and judge disagreement. Exact numerical support by construction does not establish semantic adequacy.\n")
    for role,name in (("auditor_1","Gemma"),("auditor_2","Ministral")):
        r=judges[role]
        parts.append(f"{name}: raw model detection {r['detection']['estimate']:.1%}, false alarms {r['false_alarm']['estimate']:.1%}; "
            f"combined pipeline detection {r['hybrid_detection']['estimate']:.1%}, false alarms {r['hybrid_false_alarm']['estimate']:.1%}; "
            f"separate semantic detection {r['semantic_detection']['estimate']:.1%}. Its combined calibration {'passes' if r['pipeline_calibration_gate'] else 'fails'}; {r['invalid']} invalid judgements across trace and calibration packets remain counted. ".replace("%",r"\%"))
    parts.append("No judge is treated as ground truth, and there is no human adjudication.\n")
    case=facts["illustrative"]
    if case["explanation"]:
        claim=case["explanation"]["claims"][0]
        parts.append(f"The prospectively chosen illustration is an adapter-B {tex(case['profile'])} trace with action \\texttt{{{tex(case['action'])}}} and sampled delay {case['delay']} minutes. "
            f"Its first urgency intervention gives a base-minus-hidden selected-action probability contrast {claim['action_probability_effect']:+.5f} and expected-decision-delay contrast {claim['delay_minutes_effect']:+.5f} minutes. "
            "The card names the intervention and units without turning this model-output difference into a claim about service causation. The case was hash-selected in the median development-effect stratum, not chosen for favorable confirmation behavior.\n")
    parts.append(figure(3))
    parts.append(r"\subsection{Interfaces, Execution Cost and Estimation}"+"\n")
    parts.append(f"The versioned boundary detects {summary['integration']['detected']:,}/{summary['integration']['faults']:,} injected faults; maximum JSON-transport and canonical-P reordering errors are both zero. "
        "Canonical D provides the same architectural invariance control. Native R is also order insensitive, so the result concerns removal of a neural display-rank dependency. "
        "Five warmed interleaved CPU blocks show the runtime cost of adding validation and projection (Fig.~\\ref{fig:cap4}); offline ledger construction, text rendering and audits are excluded. This is separate from the original teacher-versus-student comparison that included ledger construction.\n")
    parts.append("The known-probability experiment gives 0\\% coverage for the nested plug-in procedure, 90.75--92.75\\% for corrected percentile intervals and 94.5--95.25\\% for corrected studentized intervals across four settings. "
        "The latter's Monte Carlo standard errors are about one percentage point, and validation is restricted to the declared Bernoulli problems. "
        f"Fresh corrected teacher-response error is {interval(q('P','unbiased_error'),4)} for P and {interval(q('project_P','unbiased_error'),4)} for controlled P. "
        f"Their clipped teacher cross-entropies (probability floor $10^{{-8}}$) are {q('P','ce')['estimate']:.3f} and {q('project_P','ce')['estimate']:.3f} nats. "
        "Hard policy budgets can assign zero mass to teacher actions, so clipped CE does not imply finite unmodified log loss. "
        f"There are {facts['reference_metadata']['invalid']}/{facts['reference_metadata']['draws']} invalid final reference decisions, retained with the shared fallback. "
        "These diagnostic contrasts show the compatibility or cost of imposing new targets; they do not retest the original fidelity hypotheses.\n")
    parts.append(figure(4))
    replace_block("RESULTS","\n".join(parts))
    conclusion=(r"\section{Conclusion}"+"\n"
        "A broader capability evaluation exposes useful design choices beyond a single distillation objective. "
        f"The frozen behavior-control and interface comparisons are {support_label('configuration_control')} and {support_label('interface_repeatability')}, respectively; the semantic trace-improvement claim is {support_label('trace_delivery')}. "
        "The evidence supports explicit synthetic specifications, repeatable ensembles and executable traces within a bounded prototype. "
        "It also preserves the original fidelity nulls, teacher-fidelity tradeoffs and unreliable auditor behavior. "
        "The contribution is this measured, reproducible configuration-and-audit workflow; no new core optimization principle or human-training benefit is claimed.\n")
    replace_block("CONCLUSION",conclusion)
    bullets=[
        f"Fresh inventory: {summary['episode_count']:,} simulated episodes across 24 synthetic worlds in two adapters and {facts['historical_days']} October days, all exactly replayed; {facts['extracted_requests']:,} observed requests were extracted ({facts['simulation_requests']:,} observed records retained as simulation inputs). These are finite inventory and replay-check counts.",
        f"At identical target settings, controlled P has {reduction:.1f}% lower mean KL distortion than adjacent replacement: absolute means {get('project_P','kl_to_native')['estimate']:.3f} versus {get('override_P','kl_to_native')['estimate']:.3f}; their signed difference is {interval(summary['configuration_comparison'])} nats. Conformance is structural; this measures distribution preservation, not novelty of projection.",
        f"Interface: {summary['integration']['detected']:,}/{summary['integration']['faults']:,} injected faults rejected. After canonicalization, wrapped P and wrapped D both have zero tested transport/reordering error. Native unwrapped D and P retain menu-order sensitivity. This is a finite engineering conformance check.",
        f"Trace: executable numerical checks support {eligible}/{eligible} eligible exact-card outputs, with zero rendering-model calls. Separate semantic-judge support is {support_text} for cards and {baseline_text} for long free text. The semantic comparative headline is {support_label('trace_delivery')}; numerical support is not semantic certification.",
        f"Teacher fidelity tradeoff: P clipped CE {q('P','ce')['estimate']:.3f}, controlled P clipped CE {q('project_P','ce')['estimate']:.3f} nats on 32 fresh paired probes (probability floor 1e-8; hard policy zeros can imply infinite unmodified log loss). Corrected errors {interval(q('P','unbiased_error'),4)} and {interval(q('project_P','unbiased_error'),4)}.",
        "Uncertainty: corrected studentized coverage 94.5–95.25% in four artificial development settings. Both the failed nested and under-covering corrected-percentile alternatives remain reported."]
    report="# Broader operator-capability study\n\n"+"\n\n".join(bullets)+"\n\n"
    report+="The proposal-facing use is configurable synthetic actors for training exercises, repeatable scenario exploration and interface testing. Human learning gains and human behavioral validity were not measured. The original paired-distillation and mixed-data improvement hypotheses remain unestablished. Minimum-KL projection, common random numbers and removal-based explanations are inherited methods; the contribution is the scoped integration and empirical evaluation.\n\n"
    report+="| Capability | Development decision | Fresh confirmation |\n|---|---|---|\n"
    for key in summary["supported"]:report+=f"| {key.replace('_',' ')} | {'Showcase' if key in facts['selected_showcases'] else 'Retain, not selected'} | {support_label(key)} |\n"
    report+="\nAll nonnominal controlled-P scenario effects are retained:\n\n| Profile | Miss change [95% interval] | Independent/paired variance |\n|---|---|---|\n"
    for profile in PROFILES[1:]:
        r=next(r for r in precision if r["method"]=="project_P" and r["profile"]==profile and r["metric"]=="miss_fraction")
        report+=f"| {PN[profile]} | {r['effect_estimate']:+.4f} [{r['effect_lower']:+.4f}, {r['effect_upper']:+.4f}] | {r['variance_ratio']:.2f} |\n"
    report+="\nAll six operator outcome summaries (equal world/day weighting) remain visible. Misses are near ceiling even for the rule baseline, limiting service-sensitivity evidence:\n\n| Operator | Mean miss fraction | Unfinished requests | Soft-policy violation rate |\n|---|---|---|---|\n"
    for r in episode_means:report+=f"| {r['method']} | {r['miss_fraction']:.4f} | {r['unfinished']:.2f} | {r['policy_violation_rate']:.4f} |\n"
    report+="\nAuditor limitations remain part of the result:\n\n"
    for role,name in (("auditor_1","Gemma"),("auditor_2","Ministral")):
        r=judges[role]
        report+=f"- {name}: raw detection {r['detection']['estimate']:.1%}, raw false alarms {r['false_alarm']['estimate']:.1%}; combined detection {r['hybrid_detection']['estimate']:.1%}, false alarms {r['hybrid_false_alarm']['estimate']:.1%}; semantic detection {r['semantic_detection']['estimate']:.1%}. Pipeline calibration: {'pass' if r['pipeline_calibration_gate'] else 'fail'}.\n"
    report+="\nAll development prompt failures, invalid generations, fallbacks and disagreement remain in the evidence. No human ratings or adjudication were used. Plot and source paths are relative to this report:\n\n"
    report+="- [Application storyboard](../figures/extension_v2/application_storyboard.pdf): a schematic scenario/configuration/run/review workflow with an inset from the prospectively selected synthetic trace. The paper presents this overview before the four empirical figures below.\n"
    for number in range(1,5):report+=f"- [Figure {number}](../figures/extension_v2/figure{number}.pdf): {CAPTIONS[number]}\n"
    report+=f"\n[Current manuscript](../paper/main.pdf). [Single LaTeX source](../paper/main.tex). [Complete compact matrix](../results/extension_v2/). Scientific source `{lock['source_commit']}`; protocol `{lock['protocol_hash']}`. Raw evidence: `/workspace/operator_models_evidence/extension_v2`. See [HANDOFF](../HANDOFF.md) and the artifact manifest for the durable archive and exact next command.\n"
    report_path=PROJECT/"docs/capability_extension.md";report_path.write_text(report)
    claims=[
        dict(id="inventory",claim=bullets[0],evidence=dict(episodes=summary["episode_count"],replays=summary["exact_replays"],synthetic_worlds=24,adapters=2,days=facts["historical_days"],category_filtered_population=facts["observed_requests"],extracted=facts["extracted_requests"],retained=facts["simulation_requests"])),
        dict(id="control",claim=bullets[1],evidence=dict(contrast_definition="KL(controlled_P || native_P) minus KL(adjacent_P || native_P); a signed difference, not an absolute KL divergence",comparison=summary["configuration_comparison"],project=get("project_P","kl_to_native"),adjacent=get("override_P","kl_to_native"))),
        dict(id="interfaces",claim=bullets[2],evidence=dict(contract=summary["integration"],by_method=facts["interface_maxima"])),
        dict(id="traces",claim=bullets[3],evidence=dict(eligible=eligible,numerical_counts_and_model_calls=render,semantic_judge_counts=counts,calibration=summary["auditor_calibration"],headline=summary["supported"]["trace_delivery"])),
        dict(id="fidelity",claim=bullets[4],evidence=[q(m,k) for m in ("P","project_P") for k in ("ce","unbiased_error")]),
        dict(id="uncertainty",claim=bullets[5],evidence=json.loads((results/"statistics_validation.json").read_text())),
        dict(id="service_limits",claim="Simulated service misses remain near ceiling across all six operators; no municipal service improvement or demonstrated human-training gain is established.",evidence=episode_means),
        dict(id="scope",claim="The prototype supports synthetic scenario exploration; it does not establish human training gains, human behavioral validity, government integration or novelty of minimum-KL projection.",evidence=dict(human_study=False,methods_inherited=["conditional KL projection","common random numbers","removal-based explanations"],original_fidelity_hypotheses="not established"))]
    write_json(results/"manuscript_claims.json",claims)
    write_json(results/"manuscript.json",dict(timestamp=now(),protocol_hash=lock["protocol_hash"],source_commit=lock["source_commit"],
        title=PAPER_TITLE,claims=len(claims),report=str(report_path)))
    print(json.dumps(dict(report=str(report_path),claims=len(claims),manuscript="paper/main.tex",updated_blocks=3)),flush=True)


def figure(number):
    return (r"\begin{figure}[tbp]\centering"+"\n"+f"\\includegraphics[width=\\linewidth]{{figure{number}.pdf}}\n"+
        "\\Description{"+tex(DESCRIPTIONS[number])+"}\n"+
        "\\caption{"+tex(CAPTIONS[number])+"}\\label{fig:cap"+str(number)+"}\n"+r"\end{figure}"+"\n")


if __name__=="__main__":main()

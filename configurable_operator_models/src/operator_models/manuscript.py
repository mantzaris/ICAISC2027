"""Populate manuscript numbers and reviewable claims from locked numerical results."""
from __future__ import annotations

import json
import shutil

import yaml

from .analysis import read_table
from .common import file_hash, require_runpod, write_json
from .protocol import project_root, require_test


def escape(value):
    return str(value).replace("_",r"\_").replace("%",r"\%").replace("&",r"\&")


def ci(row,precision=4):
    return f"{float(row['estimate']):.{precision}f} [{float(row['lower']):.{precision}f}, {float(row['upper']):.{precision}f}]"


def generate(config):
    freeze=require_test(config)
    root=project_root()
    paper=root/"paper"
    summary=json.loads((root/"results/summary.json").read_text())
    decisions=summary["decisions"]
    fidelity=read_table("fidelity")
    def metric(method,stratum,name):
        return next(r for r in fidelity if r["method"]==method and r["stratum"]==stratum and r["metric"]==name)
    def outcome(key):
        return "supported" if decisions[key] else "not established"
    days=read_table("data_days")
    count=sum(int(r["downloaded"]) for r in days)
    eligible=summary["H2"]["eligible"]
    abstract=(r"\begin{abstract}"+"\n"
        "We evaluate configurable synthetic dispatch operators using public NYC 311 arrivals and lightweight stochastic municipal-service simulations. "
        "A 507,844-parameter action--delay model adapts finite-difference response distillation; an executable trace measures probability and delay changes when evidence is hidden. "
        f"The bounded extract contains {count:,} observed requests across 95 disjoint days; all decisions, urgency, service times and outcomes are simulated. "
        f"Matched comparisons use 50 worlds per adapter and 20 historical test days. The primary 15\\% response-error reduction with a 0.05-nat fidelity guard was {outcome('H1_A')}; "
        f"the stronger comparison with the development-selected prior method was {outcome('Hprev_A')}. "
        f"The mixed-data training target was {outcome('Hmix')}. Among 400 prescheduled traces, {eligible} met the fixed effect-size eligibility rule; "
        f"the calibrated two-judge trace-benefit target was {outcome('H2')}. "
        f"Complete-episode timing, including intervention construction, measured a {summary['H3']['speedup']:.1f}-fold geometric-mean speedup in five matched batch-one blocks. "
        "We retain nulls, invalid outputs and auditor disagreement. The evidence concerns synthetic-model fidelity and executable support, not human behavioral or municipal operational validity.\n"
        r"\keywords{Configurable simulation \and Knowledge distillation \and Civilian dispatch \and Executable traces \and Generative evaluation}"+"\n"+r"\end{abstract}"+"\n")
    (paper/"generated_abstract.tex").write_text(abstract)
    text=[]
    text.append(r"\subsection{Reference fidelity and matched comparators}")
    a=summary["fidelity"]["S_A"]
    text.append(f"The development rule selected {escape(summary['bstar'])} as $B^*$. Table~\\ref{{tab:fidelity}} reports all core methods; uncertainty clusters original worlds. "
        f"For P versus D in A, the registered error contrast was {ci(a['H1']['response_error'])}; the CE difference was {ci(a['H1']['fidelity_guard'],3)} nats. "
        f"H1 with its fidelity guard was {outcome('H1_A')}. The P versus $B^*$ error contrast was {ci(a['Hprev']['response_error'])}, "
        f"with CE difference {ci(a['Hprev']['fidelity_guard'],3)}; the stronger headline conjunction was {outcome('stronger_headline_A')}. "
        "Intervals crossing a registered target are not treated as evidence of improvement.\n")
    text += [r"\begin{table}[t]\caption{Primary A fidelity (95\% cluster intervals). CE is joint cross-entropy in nats. T's split-sample error is a diagnostic, not an oracle score or a correction.}\label{tab:fidelity}\centering\small",
             r"\begin{tabular}{lcc}\toprule Method & Joint CE & Paired response error\\\midrule"]
    for method in ("R","C","D","K","BT","P","P_syn","shuffle"):
        text.append(escape(method)+" & "+ci(metric(method,"S_A","ce"),3)+" & "+ci(metric(method,"S_A","response_error"),4)+r"\\")
    text += ["T (split) & --- & "+ci(metric("T_split","S_A","response_error"),4)+r"\\",r"\bottomrule\end{tabular}\end{table}"]
    b=summary["fidelity"]["S_B"]
    text.append(f"The separate B replication produced an error contrast of {ci(b['H1']['response_error'])} and a CE difference of {ci(b['H1']['fidelity_guard'],3)} nats; "
                f"the corresponding conjunction was {outcome('H1_B')}. The alternative-family A diagnostic is reported separately in the compact tables, "
                "without replacing or pooling the main reference. Configuration curves, unsigned RKD, tree and shuffled-target comparisons in Fig.~\\ref{fig:one} expose both heterogeneous responses and near-zero changes.\n")
    text += [r"\begin{figure}[p]\centering\includegraphics[width=\linewidth]{figure1.pdf}",
             r"\caption{Configuration response fidelity. A: assignment probability versus proficiency; B: delay CDF at the higher-latency endpoint. These curves describe cluster variation. C: signed-response error by control and method. D: registered error contrasts with 95\% paired intervals; negative values favor the target, and CE guards are assessed separately. All values are empirical synthetic-reference comparisons.}\label{fig:one}\end{figure}"]
    text.append(r"\subsection{Observed demand, source ablation, and simulated consequences}")
    text.append(f"The retained extract contains {count:,} observed records, with {sum(int(r['capped']) for r in days)} capped days. "
        "Figure~\\ref{fig:two} separates unscaled observed timing/categories from generated demand and simulated service outcomes. "
        f"On the 20 held-out days, the P versus P-synthetic 10\\% error contrast was {ci(summary['Hmix']['response_error'])}; "
        f"the CE difference was {ci(summary['Hmix']['fidelity_guard'],3)} nats. Hmix was {outcome('Hmix')} after Holm adjustment "
        f"($p_{{\\mathrm{{adj}}}}={summary['holm_adjusted_p']['Hmix']:.4f}$). "
        "Both methods used exactly 800 training pairs; any difference cannot be attributed to more teacher labels. "
        "The operational comparison concerns reproduction of profile-induced miss changes. Lower raw miss rates alone do not imply a better operator model, "
        "and unfinished parents remain in every declared denominator.\n")
    text += [r"\begin{figure}[p]\centering\includegraphics[width=\linewidth]{figure2.pdf}",
             r"\caption{Civilian data and simulated consequences. A/B/E use observed request fields before simulation thinning and generated mixed-world arrivals; pure-family stresses are excluded from the generator-fit comparison. C compares nominal-to-novice/slow changes in simulated due-parent misses. D/F show the equal-label mixed-data comparison, day-cluster uncertainty, retention, and fidelity guard. No panel contains observed dispatcher decisions or service outcomes.}\label{fig:two}\end{figure}"]
    text.append(r"\subsection{Executable traces and independent generative auditing}")
    selection=json.loads((root/"results/manifests/trace_selection.json").read_text())
    text.append(f"All 400 selected records underwent numerical recomputation. The maximum selected-action ledger discrepancy was {selection['max_ledger_replay_error']:.3g}; "
        f"the maximum saved-prediction discrepancy was {selection['max_prediction_replay_error']:.3g}. "
        f"Exactly {eligible}/400 records met the fixed directional-claim eligibility threshold. "
        "The selection was independent of explanation quality and did not replace low-effect cases.\n")
    for role,label in (("auditor_1","Gemma"),("auditor_2","Ministral")):
        cal=summary["H2"]["calibration"][role]
        effect=summary["H2"]["judges"][role]["effect"]
        text.append(f"{label} detected {cal['detection']['estimate']:.0%} of final corruptions (95\\% interval "
            f"{cal['detection']['lower']:.1%}--{cal['detection']['upper']:.1%}) with {cal['false_alarm']['estimate']:.0%} false alarms "
            f"({cal['false_alarm']['lower']:.1%}--{cal['false_alarm']['upper']:.1%}). Its calibration gate {'passed' if cal['gate'] else 'failed'}. ".replace("%",r"\%")
            .replace(r"\\%",r"\%"))
        if effect["estimate"] is not None:
            text.append(f"Its ledger-minus-record failure difference was {ci(effect,3)}. ")
    text.append(f"The H2 conjunction was {outcome('H2')} ($p_{{\\mathrm{{adj}}}}={summary['holm_adjusted_p']['H2']:.4f}$), "
        "with calibration, coverage, eligibility and numerical replay retained as additional gates. "
        "Figure~\\ref{fig:three} reports judge disagreement and numerical support separately; failed gates leave semantic scores descriptive.\n")
    text += [r"\begin{figure}[p]\centering\includegraphics[width=\linewidth]{figure3.pdf}",
             r"\caption{Trace support and audit reliability. A includes missing and abstaining eligible explanations in failure denominators; the dashed line marks 80\% coverage. B recomputes saved decisions and interventions (zero is displayed at $10^{-12}$). C shows detection for each held-out corruption and correct acceptance of clean controls; each corruption has 20 cases/judge, clean controls 100. D retains independent semantic disagreement across all scheduled records.}\label{fig:three}\end{figure}"]
    text.append(r"\subsection{Runtime, amortization, and resource accounting}")
    h3=summary["H3"]
    costs=summary["costs"]
    text.append(f"On the same RTX PRO 4500 Blackwell Pod, the geometric-mean batch-one speedup was {h3['speedup']:.1f} "
        f"(95\\% interval {h3['speedup_lower']:.1f}--{h3['speedup_upper']:.1f}) across five independent matched blocks. "
        f"H3 was {outcome('H3')} after Holm adjustment ($p_{{\\mathrm{{adj}}}}={summary['holm_adjusted_p']['H3']:.4f}$). "
        f"The conservative incremental offline account was {costs['incremental_offline_seconds']/3600:.2f} hours; "
        +(f"the observed compute-time break-even was {costs['break_even_episodes']:.0f} episodes. " if costs['break_even_episodes'] is not None else "no positive break-even was observed. ")+
        "Figure~\\ref{fig:four} includes all structured interventions in P's online time and separates batch-one timing from the full four-way replay/archive pipeline. "
        "Language rendering is offline. Invoice rates were unavailable, so no dollar saving is asserted.\n")
    text += [r"\begin{figure}[p]\centering\includegraphics[width=\linewidth]{figure4.pdf}",
             r"\caption{Efficiency and portability. A: matched complete-episode batch-one throughput, including P's ledger, versus primary response error (T uses a split-reference diagnostic). B: conservative measured offline-plus-online compute-time account, not an invoice forecast. C: separate A/B fidelity intervals. D: prediction, observation/simulation and trace components; logarithmic axes are labeled.}\label{fig:four}\end{figure}"]
    (paper/"generated_results.tex").write_text("\n".join(text)+"\n")
    conclusion=(r"\section{Conclusion}"+"\n"
        f"This controlled civilian-dispatch study found the registered primary response-preservation target {outcome('H1_A')}, "
        f"the prior-method target {outcome('Hprev_A')}, and the matched mixed-data target {outcome('Hmix')}. "
        f"The two-judge trace-benefit target was {outcome('H2')}, while the complete-episode efficiency target was {outcome('H3')}. "
        "The reusable result is a bounded, auditable comparison of configured synthetic operators, with inherited finite-difference methodology, "
        "explicit action--delay semantics, and preserved uncertainty. Neither a new equation nor a fluent explanation establishes behavioral validity.\n")
    (paper/"generated_conclusion.tex").write_text(conclusion)
    shutil.copyfile(root/"references.bib",paper/"references.bib")
    claims=[]
    for key,description,evidence in (
        ("H1_A","The primary response-error target and CE guard in A",summary["fidelity"]["S_A"]["H1"]),
        ("Hprev_A","The prior-comparator target in A",summary["fidelity"]["S_A"]["Hprev"]),
        ("stronger_headline_A","The conjunction of H1 and Hprev in A",dict(H1=summary["fidelity"]["S_A"]["H1"],Hprev=summary["fidelity"]["S_A"]["Hprev"])),
        ("H1_B","The separate primary transfer replication",summary["fidelity"]["S_B"]["H1"]),
        ("Hmix","The equal-label mixed-data training target",dict(test=summary["Hmix"],adjusted_p=summary["holm_adjusted_p"]["Hmix"])),
        ("H2","The calibrated, coverage-gated trace-benefit target",dict(test=summary["H2"],adjusted_p=summary["holm_adjusted_p"]["H2"])),
        ("H3","The tenfold matched complete-episode efficiency target",dict(test=summary["H3"],adjusted_p=summary["holm_adjusted_p"]["H3"]))):
        claims.append(dict(id=key,claim=f"{description} was {outcome(key)}.",computed_status="supported" if decisions[key] else "not_established",evidence=evidence))
    claims.extend([
        dict(id="data_boundary",claim=f"The extract contains {count} observed arrival records; decisions, urgency, deadlines and service outcomes are simulated, with no human behavioral validation.",computed_status="supported",evidence=dict(downloaded_rows=count,fields=["unique_key","created_date","complaint_type","descriptor","borough"],simulation_fields=["decisions","urgency","deadlines","service_outcomes"])),
        dict(id="replay",claim="Saved selected predictions and interventions were recomputed; discrepancies are reported against the registered 1e-5 tolerance.",computed_status="supported",evidence=selection),
        dict(id="objective_lineage",claim="Equation 1 is an application-specific finite-difference Sobolev-style response penalty, not a new class of optimization objective.",computed_status="supported",evidence=dict(objective="CE + lambda * weighted squared signed finite-difference mismatch",foundation="Czarnecki et al. 2017; Park et al. 2019 distance comparator; Zhou et al. 2026 sensitivity distillation")),
        dict(id="economic_scope",claim="Measured compute amortization is reported; dollar savings are not established without the actual invoice rate.",computed_status="supported",evidence=costs)
    ])
    write_json(root/"results/claim_ledger.json",dict(protocol_hash=freeze["protocol_hash"],claims=claims))
    files={str(p.relative_to(root)):file_hash(p) for p in paper.glob("*.tex")}
    write_json(root/"results/manifests/manuscript.json",dict(protocol_hash=freeze["protocol_hash"],files=files,
        author_status="Anonymous review manuscript; author and affiliation details must be supplied for the nonanonymous source submission.",
        venue="ICAISC 2027, verified 2026-12-01: double blind, around 12 LNCS pages, deadline 2026-12-22"))


if __name__=="__main__":
    require_runpod()
    generate(yaml.safe_load((project_root()/"configs/protocol.yaml").read_text()))

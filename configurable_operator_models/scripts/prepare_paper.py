"""Presentation-only manuscript details from already frozen numerical tables.

Retain the frozen generator and every estimator/decision. Add failure counts,
interval limitations, descriptive application checks and explicit figure verdicts.
"""
import json

import yaml

from operator_models.analysis import read_table
from operator_models.common import file_hash, require_runpod, write_json
from operator_models.manuscript import generate
from operator_models.protocol import project_root

require_runpod()
root=project_root()
generate(yaml.safe_load((root/"configs/protocol.yaml").read_text()))
summary=json.loads((root/"results/summary.json").read_text())
failure=json.loads((root/"results/manifests/failures.json").read_text())
results=root/"paper/generated_results.tex"
text=results.read_text().replace(r"\begin{figure}[p]",r"\begin{figure}[tbp]")
text=text.replace("Primary A fidelity (95\\% cluster intervals).", "Primary A plug-in means and registered 95\\% nested percentile intervals; error intervals may exclude the point estimate (see limitations).")
captions={
    "All values are empirical synthetic-reference comparisons.": "P versus D (H1) and versus K (Hprev) did not establish their A targets; the B replication also failed its target. Points and nested percentiles are displayed separately.",
    "No panel contains observed dispatcher decisions or service outcomes.": "P versus P-synthetic did not establish Hmix. No panel contains observed dispatcher decisions or service outcomes.",
    "D retains independent semantic disagreement across all scheduled records.": "D retains independent semantic disagreement across all scheduled records. H2 was not established: both coverage gates and Ministral's calibration failed.",
    "D: prediction, observation/simulation and trace components; logarithmic axes are labeled.": "D: prediction, simulation and trace component times as separate log-scale points (zero at $10^{-5}$ seconds). P versus T met H3 on this Pod; A/B fidelity targets remained unmet.",
}
for before,after in captions.items():
    assert before in text
    text=text.replace(before,after)
results.write_text(text)

rates=[r for r in read_table("audit_rates") if r["stratum"]=="all" and r["condition"]=="ledger"]
rates_by={r["judge"]:r for r in rates}
fidelity=read_table("fidelity")
def metric(method,stratum):
    return next(r for r in fidelity if r["method"]==method and r["stratum"]==stratum and r["metric"]=="response_error")
def estimate(method,stratum):
    return float(metric(method,stratum)["estimate"])
invalid=sum(r["invalid"] for r in failure["rendering"].values())
retry=sum(r["retries"] for r in failure["rendering"].values())
diagnostics=[r"\subsection{Failure modes and interpretation}"]
diagnostics.append(
    f"The primary A plug-in response errors were {estimate('P','S_A'):.6f} (P), "
    f"{estimate('D','S_A'):.6f} (D), and {estimate('K','S_A'):.6f} (K), versus "
    f"{estimate('T_split','S_A'):.6f} for the split-reference diagnostic. "
    "The registered nested percentile intervals are shifted above several point estimates; this finite-reference resampling limitation is discussed below. "
    f"Against the alternative Gemma reference, P and D had errors {estimate('P','S_A_alternative'):.6f} and "
    f"{estimate('D','S_A_alternative'):.6f}. This separate diagnostic did not establish the response target and is not pooled with the main teacher.")
diagnostics.append(
    f"Of 800 scheduled explanations, {invalid} remained invalid after {retry} schema retry attempts. "
    f"Eligible ledger coverage was {100*float(rates_by['auditor_1']['coverage']):.1f}\\% under Gemma and "
    f"{100*float(rates_by['auditor_2']['coverage']):.1f}\\% under Ministral, far below the fixed 80\\% gate. "
    "The ledger's numerical reproducibility therefore did not translate into adequate natural-language coverage; a reduction in failed cases alone cannot establish H2.")
operations=read_table("operational_contrasts")
app=[]
application_text=[]
for stratum,label in (("S_A","A"),("S_B","B"),("H_A","historical A")):
    values={m:next(r for r in operations if r["stratum"]==stratum and r["method"]==m and
                  r["profile"]=="novice_slow" and r["metric"]=="reference_effect_absolute_error") for m in ("D","P")}
    app.append(dict(stratum=stratum,**{m:{k:float(values[m][k]) for k in ("estimate","lower","upper")} for m in values}))
    application_text.append(f"{label}, {float(values['P']['estimate']):.4f} [{float(values['P']['lower']):.4f}, {float(values['P']['upper']):.4f}] versus "
        f"{float(values['D']['estimate']):.4f} [{float(values['D']['lower']):.4f}, {float(values['D']['upper']):.4f}]")
diagnostics.append("For novice/slow, mean absolute simulated profile-effect error (P versus D; 95\\% intervals) was: "+"; ".join(application_text)+". "
    "These descriptive checks retain world/day and reference-repeat uncertainty. All profile/seed results are archived; none establishes real municipal effectiveness.")
(root/"paper/generated_diagnostics.tex").write_text("\n".join(diagnostics)+"\n")

ledger=json.loads((root/"results/claim_ledger.json").read_text())
ledger["claims"].extend([
    dict(id="finite_reference_limit",claim="The registered primary response-error percentiles can exclude their plug-in estimates. These unchanged intervals have not been validated for confidence coverage; failed targets do not prove equality or broadly rule out benefit.",computed_status="limitation",evidence={m:metric(m,"S_A") for m in ("D","K","P","T_split")}),
    dict(id="alternative_family",claim=f"Under the separate alternative reference, P error was {estimate('P','S_A_alternative'):.6f} and D error was {estimate('D','S_A_alternative'):.6f}; the H1 diagnostic was not established and is not pooled.",computed_status="supported",evidence=summary["fidelity"]["S_A_alternative"]["H1"]),
    dict(id="rendering_coverage",claim=f"{invalid} of 800 explanations remained invalid after {retry} retry attempts. Eligible ledger coverage was {100*float(rates_by['auditor_1']['coverage']):.1f}% and {100*float(rates_by['auditor_2']['coverage']):.1f}% under the two judges, below the 80% requirement.",computed_status="supported",evidence=dict(invalid=invalid,retries=retry,scheduled=800,coverage=rates)),
    dict(id="application_scope",claim="The reported novice/slow profile-effect errors compare P and D with a synthetic reference in each adapter/source stratum; these descriptive results do not establish improvement in actual municipal service.",computed_status="supported",evidence=app),
])
write_json(root/"results/claim_ledger.json",ledger)
write_json(root/"results/manifests/manuscript_presentation.json",dict(
    script_sha256=file_hash(__file__),protocol_hash=summary["protocol_hash"],
    changes="Float placement, explicit caption verdicts, existing-table diagnostics and failure/interval limitations; no scientific estimator or decision changes.",
    generated_files={str(p.relative_to(root)):file_hash(p) for p in (root/"paper").glob("generated_*.tex")}))

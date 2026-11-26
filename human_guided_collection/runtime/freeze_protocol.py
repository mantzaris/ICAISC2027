"""Select on development only, then freeze every held-out run before scoring."""
import json
import math
from pathlib import Path
import torch
from study.common import ROOT,tensor,write_json,now,digest
from study.run import parser,source_hashes,resource_hashes

def completed(tag):
    folder=ROOT/"runs"/tag
    if not (folder/"complete.json").exists():raise RuntimeError("Incomplete development run: "+tag)
    configuration=json.loads((folder/"configuration.json").read_text())
    if configuration["source_hashes"]!=source_hashes():
        raise RuntimeError("Development source differs from the proposed frozen source: "+tag)
    return json.loads((folder/"summary.json").read_text())

def mean(rows,method,condition=None):
    return float(tensor([r["brier"] for r in rows if r["method"]==method and
                        (condition is None or r["condition"]==condition)]).mean())

def main():
    destination=ROOT/"protocol.json"
    if destination.exists():raise RuntimeError("Protocol already exists; refusing to overwrite a freeze")
    if any((ROOT/"runs").glob("evaluation_*/configuration.json")):
        raise RuntimeError("An evaluation configuration already exists before this freeze")
    completed("development_secondary_probe")
    grid=[];datasets={}
    for coefficient in (0.,.25,.5,1.):
        datasets[coefficient]={}
        for domain in ("synthetic","real"):
            tag=f"development_grid_v7_{domain}_{str(coefficient).replace('.','p')}"
            datasets[coefficient][domain]=completed(tag)
        losses={domain:mean(rows,"full") for domain,rows in datasets[coefficient].items()}
        grid.append({"coefficient":coefficient,"loss_by_domain":losses,
                     "selection_loss":sum(losses.values())/2})
    best=min(row["selection_loss"] for row in grid)
    coefficient=min(row["coefficient"] for row in grid if row["selection_loss"]<=best+1e-6)
    comparators={};comparison_losses={};precision={}
    for domain,rows in datasets[coefficient].items():
        condition="useful" if domain=="synthetic" else None
        losses={m:mean(rows,m,condition) for m in ("automatic","agentic")}
        comparison_losses[domain]=losses
        comparators[domain]="automatic" if losses["automatic"]<=losses["agentic"]+1e-6 else "agentic"
        a={r["id"]:r for r in rows if r["method"]=="full" and (condition is None or r["condition"]==condition)}
        b={r["id"]:r for r in rows if r["method"]==comparators[domain]}
        differences=tensor([a[k]["brier"]-b[k]["brier"] for k in sorted(a)])
        precision[domain]={"development_paired_sd":float(differences.std(unbiased=True)),
            "note":"Descriptive only; native episodes are clustered and this SD is not a power guarantee."}
    registry={};roles={}
    main_methods="autonomous,rules,automatic,agentic,premission,full,list,display,eig"
    def add(tag,role,**changes):
        args=vars(parser().parse_args(["--tag",tag,"--split","evaluation"]))
        args.update(coefficient=coefficient,analytical_likelihoods=True,per_regime=80,
                    methods=main_methods,batch=64)
        args.update(changes)
        registry[tag]=args;roles[tag]=role
    add("evaluation_main_synthetic","primary")
    add("evaluation_main_real","primary",domain="real")
    components={"fixed_window":{"fixed_window":True},"no_grouping":{"no_grouping":True},
                "no_expiry":{"no_expiry":True},"no_cap":{"cap":1000.},
                "constant_reliability":{"constant_reliability":True}}
    for name,changes in components.items():
        for domain in ("synthetic","real"):
            add(f"evaluation_{name}_{domain}","component_ablation",domain=domain,
                per_regime=40,methods="full",**changes)
    for domain in ("synthetic","real"):
        add(f"evaluation_automatic_eig_{domain}","automatic_score_ablation",domain=domain,
            per_regime=40,methods="automatic",coefficient=0.)
    add("evaluation_generated_forecasts","forecast_control",per_regime=40,
        methods="autonomous,automatic,full,eig",analytical_likelihoods=False)
    add("evaluation_mechanism_oracle","oracle_diagnostic",per_regime=40,methods="oracle")
    for stress in ("tight_budget","source_denial","unmodeled_onset"):
        add("evaluation_stress_"+stress,"synthetic_stress",per_regime=16,
            methods="autonomous,automatic,full,eig",stress=stress)
    add("evaluation_delayed_reports","semi_synthetic_real_stress",domain="real",
        methods="autonomous,automatic,full,eig",stress="report_delay")
    for domain in ("synthetic","real"):
        add("evaluation_secondary_"+domain,"model_substitution",domain=domain,per_regime=8,
            methods="automatic,agentic,full,eig",model_label="secondary")
        for offset in (100003,200003):
            add(f"evaluation_seed_{offset}_{domain}","nested_decoding_repeat",domain=domain,
                per_regime=8,methods="automatic,agentic,full,eig",decode_offset=offset)
    add("evaluation_weight_one","coefficient_sensitivity",per_regime=40,
        methods="automatic,full",coefficient=1.)
    protocol={"version":1,"frozen_utc":now(),"source_hashes":source_hashes(),
        "resource_hashes":resource_hashes(),
        "analysis_hashes":{name:digest((ROOT/name).read_bytes()) for name in
                           ("analysis/statistics.py","analysis/evaluate.py")},
        "primary_runs":{"synthetic":"evaluation_main_synthetic","real":"evaluation_main_real"},
        "coefficient":coefficient,"comparators":comparators,
        "development_selection":{"grid":grid,"comparator_losses":comparison_losses,
            "tie_tolerance":1e-6,"paired_dispersion":precision,
            "rule":"Minimize equal-domain development loss; smaller coefficient wins ties. Select domain comparator on its primary development population."},
        "sample_plan":{"synthetic_independent_worlds":320,"synthetic_report_variants":3,
            "native":"all 261 coverage-eligible catchment/date episodes; 2024–2025",
            "component_synthetic_worlds":160,"stress_synthetic_worlds":64,
            "secondary_synthetic_worlds":32,"secondary_native":"all native episodes",
            "rationale":"Fixed bounded-runtime cohort, exceeding the 160-world planning floor; no test-dependent expansion."},
        "claims":{"H1_margin":-.02,"H2_margin":-.01,"protection_margin":.02,
            "bootstrap_draws":10000,"bootstrap_seed":451,"one_sided_alpha":.025,
            "primary_populations":"H1: useful synthetic and native separately. H2: all assigned misleading synthetic.",
            "independence":"Synthetic latent worlds; native cross-catchment calendar fortnights; 28-day sensitivity."},
        "invalid_policy":"Retain episodes; reject invalid knowledge; numerical fallback. Feasible-action/domain/report-ID grammar. No silent quote repair.",
        "registered_runs":registry,"run_roles":roles,
        "analysis_plan_sha256":digest((ROOT/"docs/analysis_plan.md").read_bytes()),
        "deadline_utc":json.loads((ROOT/"runtime/session.json").read_text())["deadline_utc"],
        "registration_scope":"Prospective repository freeze, not an external registry. No held-out performance inspected."}
    write_json(destination,protocol)
    print(json.dumps({"frozen_utc":protocol["frozen_utc"],"coefficient":coefficient,
                     "comparators":comparators,"registered_runs":len(registry),"grid":grid},indent=2))

if __name__=="__main__":main()

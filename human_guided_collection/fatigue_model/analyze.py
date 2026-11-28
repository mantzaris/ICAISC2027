"""GPU scenarios over immutable trace-derived features; no agent or policy reruns."""
import gzip
import json
import time
import torch
from study.common import ROOT, tensor, digest, now, write_json
from analysis.statistics import randomization_p, holm
from .freeze import verify
from .model import FEATURES, METHODS, REFERENCES, DOMAINS, SCENARIOS
from .model import load, accumulation_factor, bootstrap_means, linear_boundary

OUT=ROOT/"fatigue_model/results"


def read_input(tag):
    manifest=json.loads((ROOT/"attention_metrics/results"/(tag+"_extraction.json")).read_text())
    path=ROOT/manifest["output"]
    if digest(path.read_bytes())!=manifest["output_sha256"]:raise ValueError("Changed per-episode input")
    with gzip.open(path,"rt") as stream:rows=[json.loads(line) for line in stream]
    if len(rows)!=manifest["rows"]:raise ValueError("Incomplete input")
    return rows,dict(tag=tag,path=manifest["output"],sha256=manifest["output_sha256"],rows=len(rows))


def align(rows,domain):
    lookup={(r["id"],r["method"]):r for r in rows if r["domain"]==domain}
    names=sorted({key[0] for key in lookup})
    methods=[m for m in METHODS if any(key[1]==m for key in lookup)]
    if len(lookup)!=len(names)*len(methods):raise ValueError("Unmatched policies")
    groups=[];x=[];brier=[]
    for key in names:
        matched=[lookup[(key,m)] for m in methods]
        if len({(r["truth"],r["group"]) for r in matched})!=1:raise ValueError("Unpaired worlds")
        groups.append(matched[0]["group"])
        x.append([[r[k] for k in FEATURES] for r in matched])
        brier.append([r["brier"] for r in matched])
    return dict(names=names,methods=methods,groups=groups,x=tensor(x),brier=tensor(brier))


def bounds(samples):
    return torch.quantile(samples,tensor([.025,.975]),dim=0)


def grid(aligned):
    a=torch.linspace(0,2,21,device="cuda",dtype=torch.float64)
    b=torch.linspace(0,2,5,device="cuda",dtype=torch.float64)
    c=torch.linspace(0,8,41,device="cuda",dtype=torch.float64)
    q=tensor([1.,1.5,2.])
    settings=torch.cartesian_prod(a,b,c,q)
    outputs=[]
    for start in range(0,len(settings),96):
        p=settings[start:start+96]
        coeff=torch.stack((torch.ones_like(p[:,0]),p[:,0]/25,p[:,1],p[:,2]),-1)
        effort=torch.einsum("nmd,pd->pnm",aligned["x"],coeff)
        outputs.append(effort.pow(p[:,3,None,None]).mean(1))
    means=torch.cat(outputs)
    methods=aligned["methods"];s=methods.index("selective_value")
    shape=(21,5,41,3)
    reductions={ref:(1-means[:,s]/means[:,methods.index(ref)]).reshape(shape) for ref in REFERENCES}
    summaries={ref:dict(minimum=float(v.min()),maximum=float(v.max()),
        settings_with_lower_mean=int((v>1e-12).sum()),settings_with_higher_mean=int((v < -1e-12).sum())) for ref,v in reductions.items()}
    f=reductions["fixed_one"]
    figure=dict(a=a.tolist(),c=c.tolist(),q=q.tolist(),b=1.,
        fixed_one_reduction=f[:,2,:,:].permute(2,0,1).tolist(),
        minimum_across_b_q=f.amin(dim=(1,3)).tolist())
    return dict(settings=settings,methods=methods,means=means),summaries,figure


def main():
    p=verify();started=time.monotonic()
    torch.set_num_threads(4);torch.cuda.reset_peak_memory_stats()
    prior=json.loads((ROOT/"attention_metrics/results/final.json").read_text())
    all_rows={};inputs=[]
    for tag in prior["summary"]:
        all_rows[tag],evidence=read_input(tag);inputs.append(evidence)
    primary={d:align(all_rows["repair_primary"],d) for d in DOMAINS}
    summary={};contrasts=[];native28=[];curves={};boundaries={};grid_results={};grid_summary={}
    quality_error=0.
    for tag,rows in all_rows.items():
        summary[tag]={}
        for domain in DOMAINS:
            cohort=primary[domain] if tag=="repair_primary" else align(rows,domain)
            summary[tag][domain]={}
            for scenario,settings in SCENARIOS.items():
                values=load(cohort["x"],**settings)
                mean=values.mean(0)
                summary[tag][domain][scenario]={m:float(mean[j]) for j,m in enumerate(cohort["methods"])}
            quality=cohort["brier"].mean(0)
            summary[tag][domain]["brier"]={m:float(quality[j]) for j,m in enumerate(cohort["methods"])}
            for j,m in enumerate(cohort["methods"]):
                quality_error=max(quality_error,abs(float(quality[j])-prior["summary"][tag][domain][m]["brier"]))
    if quality_error>1e-12:raise ValueError("Original predictive outcomes changed")
    for domain,cohort in primary.items():
        methods=cohort["methods"];s=methods.index("selective_value")
        for scenario,settings in SCENARIOS.items():
            values=load(cohort["x"],**settings)
            mean,draws=bootstrap_means(values,cohort["groups"],p["draws"],p["bootstrap_seed"])
            if scenario=="unit_linear":
                factor=accumulation_factor();ci=bounds(draws)
                curves[domain]=dict(cases=list(range(33)),rho=.95,eta=.1,
                    methods={m:dict(mean=(factor*mean[j]).tolist(),lower=(factor*ci[0,j]).tolist(),upper=(factor*ci[1,j]).tolist()) for j,m in enumerate(methods)})
            for reference in REFERENCES:
                r=methods.index(reference)
                diffs=draws[:,s]-draws[:,r]
                reductions=1-draws[:,s]/draws[:,r]
                ci=bounds(diffs).tolist();ratio_ci=bounds(reductions).tolist()
                item=dict(domain=domain,scenario=scenario,reference=reference,settings=settings,
                    episodes=len(values),clusters=len(set(cohort["groups"])),mean_selective=float(mean[s]),mean_reference=float(mean[r]),
                    difference=float(mean[s]-mean[r]),difference_lower=ci[0],difference_upper=ci[1],
                    reduction=float(1-mean[s]/mean[r]),reduction_lower=ratio_ci[0],reduction_upper=ratio_ci[1],
                    confidence=.95,p_one_sided=randomization_p((values[:,s]-values[:,r]).tolist(),cohort["groups"],seed=p["randomization_seed"],draws=p["draws"]))
                contrasts.append(item)
            if domain=="semi_native":
                groups=["block28_"+str(int(g.split("_")[1])//2) for g in cohort["groups"]]
                _,draws28=bootstrap_means(values,groups,p["draws"],p["bootstrap_seed"])
                for reference in REFERENCES:
                    r=methods.index(reference);ratio=bounds(1-draws28[:,s]/draws28[:,r]).tolist()
                    native28.append(dict(scenario=scenario,reference=reference,clusters=len(set(groups)),reduction_lower=ratio[0],reduction_upper=ratio[1]))
            write_json(OUT/"checkpoint.json",dict(updated_utc=now(),phase="scenario_inference",domain=domain,scenario=scenario,contrasts=len(contrasts)))
        if domain=="synthetic":
            f=methods.index("fixed_one")
            delta=cohort["x"][:,s,:]-cohort["x"][:,f,:]
            mean,draws=bootstrap_means(delta,cohort["groups"],p["draws"],p["bootstrap_seed"])
            for a,b,name in ((1.,1.,"unit_costs"),(0.,0.,"operations_only")):
                samples=linear_boundary(draws,a=a,b=b)
                if not bool(torch.isfinite(samples).all()):raise ValueError("Unstable boundary denominator")
                ci=bounds(samples).tolist()
                boundaries[name]=dict(a=a,b=b,c_star=float(linear_boundary(mean,a=a,b=b)),lower=ci[0],upper=ci[1],confidence=.95)
        raw,grid_summary[domain],phase=grid(cohort)
        grid_results[domain]=raw
        write_json(OUT/("plot_"+domain+".json"),dict(curves=curves[domain],phase=phase))
        write_json(OUT/"checkpoint.json",dict(updated_utc=now(),phase="grid",domain=domain,settings=len(raw["settings"])))
    if len(contrasts)!=p["comparisons"]:raise ValueError("Incomplete scenario family")
    for item,adjusted in zip(contrasts,holm([c["p_one_sided"] for c in contrasts])):
        item.update(p_holm=adjusted,supported_proxy_reduction=adjusted<.05 and item["reduction_lower"]>0)
    # The published common-retention property is checked on a wide deterministic grid.
    maximum_scale_error=0.
    for rho in (0.,.5,.9,.95,.99,1.):
        for eta in (0.,.1,1.):
            factor=accumulation_factor(rho=rho,eta=eta)[1:]
            for domain,cohort in primary.items():
                means=load(cohort["x"],**SCENARIOS["unit_linear"]).mean(0)
                s=cohort["methods"].index("selective_value")
                for ref in REFERENCES:
                    r=cohort["methods"].index(ref)
                    err=(1-means[s]*factor/(means[r]*factor)-(1-means[s]/means[r])).abs().max()
                    maximum_scale_error=max(maximum_scale_error,float(err))
    phi_difference=max(abs(summary["repair_primary"][d][s][m]-summary["repair_secondary"][d][s][m])
        for d in DOMAINS for s in SCENARIOS for m in METHODS)
    numerical=ROOT/"runs/fatigue_model/grid.pt";numerical.parent.mkdir(parents=True,exist_ok=True)
    torch.save(grid_results,numerical)
    result=dict(completed_utc=now(),status=p["status"],protocol_sha256=digest(p),inputs=inputs,
        scenarios=SCENARIOS,summary=summary,contrasts=contrasts,comparison_family=24,native_28day=native28,
        linear_break_even=boundaries,grid_summary=grid_summary,grid_settings_per_domain=p["grid_settings"],
        grid_artifact=dict(path=str(numerical.relative_to(ROOT)),bytes=numerical.stat().st_size,sha256=digest(numerical.read_bytes())),
        checks=dict(original_brier_maximum_error=quality_error,phi_maximum_difference=phi_difference,common_retention_maximum_ratio_error=maximum_scale_error),
        resources=dict(seconds=time.monotonic()-started,device=torch.cuda.get_device_name(),peak_cuda_bytes=torch.cuda.max_memory_allocated()),
        interpretation="Conditional uncalibrated fatigue-load model. Expected curves are analytic transforms of observed proxy means; no human ratings, effort calibration, visual clutter or fatigue-related performance effects are measured. Original failed primary claim is unchanged.")
    write_json(OUT/"final.json",result)
    write_json(OUT/"checkpoint.json",dict(updated_utc=now(),phase="complete",final_sha256=digest((OUT/"final.json").read_bytes())))
    print(json.dumps(dict(completed_utc=result["completed_utc"],checks=result["checks"],resources=result["resources"])),flush=True)


if __name__=="__main__":main()

"""Development-only coverage experiment with exactly known scalar response error."""
import json
import numpy as np
from scipy.stats import t
from operator_models.common import digest, require_runpod, write_json
from study import paths, csv_write


def main():
    require_runpod()
    root,results=paths()
    rng=np.random.default_rng(746203)
    output=[]
    # Target delta is .2 in every world; student delta .15: true squared error .0025.
    truth=(.15-.2)**2
    experiments,bootstraps=400,500
    for worlds in (24,48):
        for draws in (16,64):
            points={k:[] for k in ("plugin","unbiased")}
            coverage={k:[] for k in ("nested_plugin","world_unbiased","world_studentized")}
            widths={k:[] for k in coverage}
            for _ in range(experiments):
                q0=rng.uniform(.2,.4,worlds)
                q1=q0+.2
                first=rng.binomial(draws,q0)/draws
                second=rng.binomial(draws,q1)/draws
                raw=(.15-(second-first))**2
                noise=(first*(1-first)+second*(1-second))/(draws-1)
                corrected=raw-noise
                points["plugin"].append(raw.mean())
                points["unbiased"].append(corrected.mean())
                index=rng.integers(worlds,size=(bootstraps,worlds))
                noisy0=rng.binomial(draws,first[index])/draws
                noisy1=rng.binomial(draws,second[index])/draws
                estimates={"nested_plugin":((.15-(noisy1-noisy0))**2).mean(1),
                           "world_unbiased":corrected[index].mean(1)}
                standard_error=corrected.std(ddof=1)/np.sqrt(worlds)
                resampled_standard_error=corrected[index].std(1,ddof=1)/np.sqrt(worlds)
                pivots=(corrected[index].mean(1)-corrected.mean())/np.maximum(resampled_standard_error,1e-12)
                for method,value in estimates.items():
                    lo,hi=np.quantile(value,[.025,.975])
                    coverage[method].append(lo<=truth<=hi)
                    widths[method].append(hi-lo)
                low_pivot,high_pivot=np.quantile(pivots,[.025,.975])
                lo,hi=corrected.mean()-high_pivot*standard_error,corrected.mean()-low_pivot*standard_error
                coverage["world_studentized"].append(lo<=truth<=hi)
                widths["world_studentized"].append(hi-lo)
            for method in coverage:
                point=points["plugin" if method=="nested_plugin" else "unbiased"]
                output.append(dict(method=method,worlds=worlds,draws_per_endpoint=draws,experiments=experiments,
                    truth=truth,mean_estimate=float(np.mean(point)),bias=float(np.mean(point)-truth),
                    coverage=float(np.mean(coverage[method])),mean_width=float(np.mean(widths[method])),
                    coverage_mc_standard_error=float(np.sqrt(np.mean(coverage[method])*(1-np.mean(coverage[method]))/experiments))))
    record=dict(exploratory_development_only=True,rows=output,
        scope="Known Bernoulli response difference, independent worlds; this does not establish coverage for all study conditions.",
        selected_estimator="unbiased finite-reference quadratic error, studentized whole-world bootstrap; retain signed estimates",
        development_revision="The percentile interval covered only 90.75%-92.75% in the first validation. Add a studentized interval before confirmation; keep every candidate result.",
        gate_pass=all(r["coverage"]>=.90 and abs(r["bias"])<.001 for r in output if r["method"]=="world_studentized"))
    csv_write(results/"statistics_validation.csv",output)
    if (results/"statistics_validation.json").exists():
        previous=json.loads((results/"statistics_validation.json").read_text())
        write_json(root/f"statistics_validation_prior_{digest(previous)[:16]}.json",previous)
    write_json(results/"statistics_validation.json",record)
    write_json(root/"statistics_validation.json",record)
    print(json.dumps(record,indent=2))


if __name__=="__main__":main()

"""Inspect hypothetical forecasts and uncertainty without accessing test outcomes."""
import json
import torch
from study.common import ROOT,tensor,write_json
from study.synthetic import catalog,nominal_table

generated=tensor(json.loads((ROOT/"runtime/generated_likelihoods.json").read_text())["probabilities"])
analytic=nominal_table(catalog())
error=(generated-analytic).abs()
result={"n_probabilities":generated.numel(),"mean_absolute_error":float(error.mean()),
        "maximum_absolute_error":float(error.max()),"errors_over_point_one":int((error>.1).sum()),
        "per_source_mae":error.mean((0,1)).tolist(),"device":str(error.device),
        "note":"Comparison uses declared hypothetical sensor conditions, not held-out observations."}
write_json(ROOT/"results/likelihood_diagnostic.json",result)
print(json.dumps(result,indent=2))

#!/usr/bin/env python3
"""Join disjoint closed-stage receipts; this analysis issues no model calls."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs={}
def load(name):
 p=ROOT/'data/manifests'/name;inputs[str(p.relative_to(ROOT))]=sha(p);return json.loads(p.read_text())
base=load('closed_development_costs_through_v4.json')
timing=load('timing_validation_v1_independent_audit.json')
mutation=load('mutation_target_v5_independent_audit.json')
assert base['status']=='closed_inventory_through_sampling_mutation_v4'
assert timing['status']=='closed_fixed_policy_timing_panel_independently_reconciled'
assert mutation['status']=='closed_mutation_target_v5_independently_audited'
# Actual collector clocks independently establish separation of the new stages.
timing_run=Path(timing['directory']);timing_manifest=json.loads((timing_run/'manifest.json').read_text())
windows=[json.loads((Path(j['directory'])/'telemetry.json').read_text()) for j in timing_manifest['jobs']]
mutation_window=json.loads((Path(mutation['directory'])/'telemetry_summary.json').read_text())
last_base=json.loads((ROOT/'data/manifests/mutation_exploration_v4_independent_audit.json').read_text())
last_base_window=json.loads((Path(last_base['directory'])/'telemetry_summary.json').read_text())
assert last_base_window['wall_end']<windows[0]['wall_start']
assert all(a['wall_end']<b['wall_start'] for a,b in zip(windows,windows[1:]))
assert windows[-1]['wall_end']<mutation_window['wall_start']
rows=[{'stage':'all_closed_development_through_sampling_v4',**base['totals']},
      {'stage':'fixed_policy_paired_timing_24_cases','physical_model_calls':timing['actual_physical_calls'],'allocated_gpu_seconds':timing['actual_gpu_seconds'],'board_energy_joules':timing['actual_gpu_energy_joules']},
      {'stage':'target_emitter_v5_24_calls','physical_model_calls':mutation['model_requests'],'allocated_gpu_seconds':mutation['allocated_gpu_seconds'],'board_energy_joules':mutation['gpu_energy_joules']}]
totals={k:sum(r[k] for r in rows) for k in base['totals']}
assert totals['physical_model_calls']==5157
result={'schema':1,'status':'closed_inventory_through_target_v5','confirmatory':False,'actual_model_calls_by_analysis':0,'cohorts':rows,'totals':totals,'input_sha256':inputs,'analysis_sha256':sha(Path(__file__)),'new_collector_windows_nonoverlapping':True,'interpretation':'Allocated wall intervals on one selected RTX GPU, not kernel-active time. Failed/identity/invalid outputs retained. Timing equivalence was not demonstrated; mutation operator gate passed, with no candidate runtime evaluated.','exclusions':['All later descriptor/search/fixed-LLM runs.','CPU training, native validation, audits and plotting: zero model calls, separately reported CPU costs.','Unobserved server setup/idle, GPU work outside explicit inventories, and host electricity: unknown, not zero.']}
(ROOT/'data/manifests/closed_development_costs_through_v5.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(totals,indent=2))

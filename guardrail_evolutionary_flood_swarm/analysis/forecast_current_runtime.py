#!/usr/bin/env python3
"""Explicit capacity scenarios from current development evidence; not a frozen forecast."""
import argparse,gzip,hashlib,json,statistics,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    protocol=load(ROOT/'protocol_draft.json');metrics=[];raw=[];sources={}
    for seed in (100,2001):
        d=ROOT/f'work/private_plan_v4/qualification-seed{seed}-attempt0';manifest=load(d/'manifest.json')
        assert manifest['status']=='completed'
        for name in ('metrics.json','model_raw.jsonl.gz'):
            assert sha(d/name)==manifest['artifact_sha256'][name]
        metrics.append(load(d/'metrics.json'));raw.extend(json.loads(line) for line in gzip.open(d/'model_raw.jsonl.gz','rt'))
        sources[str(d.relative_to(ROOT)/'manifest.json')]=sha(d/'manifest.json')
    service=[r['end_wall']-r['dispatch_wall'] for r in raw]
    n8=statistics.mean(m['model_requests'] for m in metrics)
    avg_service=statistics.mean(service);per_call_alloc=sum(m['gpu_seconds'] for m in metrics)/len(raw)
    direct=ROOT/'work/process_fidelity_v4/direct-n4-attempt0/manifest.json';d=load(direct)
    assert d['status']=='completed';n4=d['model_calls'];sources[str(direct.relative_to(ROOT))]=sha(direct)
    panel=ROOT/'data/manifests/panel_integration_independent_audit.json'
    sources[str(panel.relative_to(ROOT))]=sha(panel)
    # All four observed v3 probes:18,18,15,14. Kept distinct from v4-qualified runtime.
    probe_calls=statistics.mean([18,18,15,14])
    rows=[]
    for row in protocol['llm_workload_rows']:
        factors=row['factors'];rid=row['id'];old=row['estimated_requests']
        if 'mean_calls' not in factors:
            rows.append({'stage':rid,'old_requests':old,'current_policy_scenario_requests':old,'basis':'unchanged planning allowance; new mutation revision/tuning demand not measured','real_time_episode_horizon_hours':0.0});continue
        episodes=old/factors['mean_calls'];assert episodes.is_integer()
        if 'probe' in rid:mean=probe_calls;seconds=30;basis='historical v3 four-probe proxy; v4 probe mean unmeasured'
        elif rid.endswith('_4'):mean=n4;seconds=180;basis='one current v4 four-body direct episode; engine/method transfer unmeasured'
        elif rid=='scale_16_per_body':mean=2*n8;seconds=180;basis='linear body-count scenario; current v4 N16 unmeasured'
        elif rid=='scale_24_per_body':mean=3*n8;seconds=180;basis='linear body-count scenario; current v4 N24 unmeasured'
        else:mean=n8;seconds=180;basis='two current v4 fixed-policy healthy N8 episodes; other regimes/methods unmeasured'
        rows.append({'stage':rid,'episodes_or_forks':int(episodes),'old_requests':old,'scenario_mean_calls':mean,
          'current_policy_scenario_requests':episodes*mean,'basis':basis,'real_time_episode_horizon_hours':episodes*seconds/3600})
    requests=sum(r['current_policy_scenario_requests'] for r in rows)
    result={'status':'development_capacity_scenarios_not_full_row_qualified_forecast','confirmatory':False,
       'analysis_sha256':sha(Path(__file__)),'protocol_sha256':sha(ROOT/'protocol_draft.json'),'sources':sources,
       'observed_v4_n8_episodes':2,'observed_v4_n8_requests':len(raw),'observed_mean_calls_n8':n8,
       'observed_v4_n4_episodes':1,'observed_mean_calls_n4':n4,'mean_v4_worker_service_seconds':avg_service,
       'mean_v4_allocation_seconds_per_request':per_call_alloc,'rows':rows,
       'old_planned_subtotal':protocol['estimated_request_subtotal'],'current_policy_scenario_requests':requests,
       'real_time_episode_horizon_hours':sum(r['real_time_episode_horizon_hours'] for r in rows),
       'optimistic_perfect_two_worker_packing_service_hours':requests*avg_service/2/3600,
       'observed_n8_allocation_per_request_extrapolation_hours':requests*per_call_alloc/3600,
       'not_a_lower_bound_or_confidence_interval':True,
       'interpretation':'At current policy request rates, the original matrix exceeds three weeks of continuous single-GPU capacity under both stated scenarios. Later policies can change counts and service lengths; this is a development scheduling risk, not proof that every implementation or reduced design is infeasible.',
       'unknowns':['Current v4 evolutionary/probe/evolved-schema performance','Current v4 N16/N24 and fixed-total scaling','Long-prompt service and native/process costs','Paired calibrated-versus-wall validation','Post-optimization request count changes','Full raw storage and verified-backup growth','Additional development, failures, reserve extensions and analysis/manuscript time'],
       'scope_rule':'Do not treat these proxies as completed row-specific measurements or silently reduce scientific samples. Preserve heldout banks and margins. No rental prices or GPU-active-time claims.',
       'conference_deadline':{'date':'2026-12-22','official_url':'https://icaisc.eu/','rechecked_utc_date':'2026-12-01','timezone_or_cutoff':'not stated on checked page'}}
    with args.out.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:result[k] for k in ['status','current_policy_scenario_requests','real_time_episode_horizon_hours','optimistic_perfect_two_worker_packing_service_hours','observed_n8_allocation_per_request_extrapolation_hours']},indent=2))
if __name__=='__main__':main()

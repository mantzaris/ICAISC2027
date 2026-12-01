#!/usr/bin/env python3
"""Prospective capacity arithmetic after the closed timing screen; no model work."""
import argparse, hashlib, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    paths={'capacity':ROOT/'data/manifests/current_runtime_capacity_v4.json',
           'timing':ROOT/'data/manifests/timing_validation_v1_independent_audit.json',
           'reserve':ROOT/'configs/development_request_reserve_v1.json',
           'protocol':ROOT/'protocol_draft.json'}
    values={key:json.loads(path.read_text()) for key,path in paths.items()}
    assert values['timing']['screen_passed'] is False
    assert values['capacity']['protocol_sha256']==sha(paths['protocol'])
    core=('base_search','search_probes','finalist_validation','finalist_probes','confirmatory')
    rows=[row for row in values['capacity']['rows'] if row['stage'] in core]
    assert {row['stage'] for row in rows}==set(core)
    protocol_rows={row['id']:row for row in values['protocol']['llm_workload_rows']}
    for row in rows:
        declared=protocol_rows[row['stage']]
        factors=declared['factors']
        count=math.prod(value for key,value in factors.items() if key!='mean_calls')
        assert count==row['episodes_or_forks']
        assert count*factors['mean_calls']==declared['estimated_requests']
        row['protocol_factors']=factors
        duration=30 if 'probe' in row['stage'] else 180
        assert abs(row['real_time_episode_horizon_hours']-row['episodes_or_forks']*duration/3600)<1e-9
    hours=sum(row['real_time_episode_horizon_hours'] for row in rows)
    assert abs(hours-684)<1e-9
    descriptor_hours=19*(4*180+4*30)/3600
    fixed_hours=144*180/3600
    result={'schema':1,'status':'prospective_measured_wall_capacity_scenario_not_a_completion_forecast',
        'confirmatory':False,'actual_model_calls_by_analysis':0,'analysis_sha256':sha(__file__),
        'input_sha256':{str(path.relative_to(ROOT)):sha(path) for path in paths.values()},
        'timing_screen':'fixed-policy equivalence not demonstrated; no global calibrated-time authorization',
        'core_rows':rows,'core_nominal_horizon_hours':hours,'core_nominal_continuous_days':hours/24,
        'new_descriptor_nominal_hours':descriptor_hours,'new_fixed_llm_tuning_nominal_hours':fixed_hours,
        'core_plus_two_new_development_panels_nominal_hours':hours+descriptor_hours+fixed_hours,
        'assumptions':['One exclusive local GPU experiment stage at a time, with two concurrent model requests within each stage.',
            'Every planned candidate is eligible and every episode/fork runs its full declared horizon using measured wall-clock scheduling.',
            'No pipeline parallelism between independent episodes and no accelerated calibrated timing shortcut.',
            'The original workload counts remain unchanged; this arithmetic does not freeze or reduce the protocol.'],
        'limits':['Not a hard lower bound: invalid/identity search proposals skip rollouts, and execution/policy failures can truncate stages.',
            'Not an upper bound: model setup, drains, audits, mutation generation, extra equal-time search, failures and other development add time.',
            'The core subset excludes mechanisms, scaling, native/process transfer, operating conditions, controller-bound diagnostics and the unresolved paired timing diagnostic.',
            'Changing a calibrated timing arm to a second wall-clock arm would change its scientific question; this analysis does not do so.',
            'The historical602–794GPU-hour request-service scenarios are retained, but do not establish a shorter completion schedule for the measured wall-clock lane.',
            'The142064-request reserve is still a provisional accounting allocation, not proof that the full observed-request workload fits650000 calls.',
            'No guarantee is made that adequate baselines, descriptor bins, power or hypotheses will pass.'],
        'interpretation':'The nominal full core alone spans28.5continuous days on the declared serial measured-wall lane, before additional development and diagnostics. A December22 completion cannot be promised from this scenario. Preserve original scope and margins unless the user authorizes a prospective change.'}
    with args.output.open('x') as stream:
        json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps({key:result[key] for key in ('status','core_nominal_horizon_hours','core_nominal_continuous_days','core_plus_two_new_development_panels_nominal_hours')},indent=2))
if __name__=='__main__':main()

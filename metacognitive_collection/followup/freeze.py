"""Freeze the follow-up only after development and before held-out execution."""
import datetime
import hashlib
import json
from pathlib import Path

from src.runner import source_hash
from followup.run import ROOT, code_hashes


def main():
    target=ROOT/'followup/protocol.json'
    if target.exists(): raise RuntimeError('Protocol already exists; do not silently refreeze')
    tasks=json.loads((ROOT/'followup/configs/evaluation.json').read_text())
    for task in tasks:
        if (ROOT/'followup/runs'/task['run_id']).exists(): raise RuntimeError('Evaluation already opened')
    for name in ('development_synthetic_v1','development_real_v1'):
        if not (ROOT/'followup/runs'/name/'complete.json').exists(): raise RuntimeError('Development incomplete')
    development_replay=json.loads((ROOT/'followup/results/development_replay.json').read_text())
    assert development_replay['status']=='passed' and development_replay['episodes']==556
    assert development_replay['decisions']==35584 and development_replay['prompt_checks']==8896
    split=json.loads((ROOT/'followup/data/split_manifest.json').read_text())
    test_n=sum(w['split']=='test' for w in split['windows'])
    episodes=decisions=generations=0
    for task in tasks:
        if task['domain']=='real': worlds=test_n
        else:
            first,last=map(int,task['seeds'].split(':'));worlds=(last-first)*len(task.get('regimes',['stable','world_change','drift','false_reports']))
        n=worlds*len(task['methods']);horizon=task['config']['horizon'];period=task['config']['belief_period']
        episodes+=n;decisions+=n*horizon;generations+=n*((horizon+period-1)//period)
    original=json.loads((ROOT/'preregistration.json').read_text())
    assert source_hash(ROOT)==original['source_sha256']
    resources=dict(original['model_file_sha256'])
    for path in sorted((ROOT/'followup/data').glob('*')):
        if path.is_file() and path.suffix in ('.json','.csv','.zip'):
            resources[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
    if len(list((ROOT/'followup/data').glob('real_likelihood_*.json')))!=1: raise RuntimeError('Expected one frozen real likelihood table')
    analyses={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ('followup/report.py','followup/replay.py','followup/figure_data.py','analysis/statistics.py')}
    result={'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'scope':'Separate prospective local follow-up designed after observing the first study; not a public registry.',
            'first_study_commit':'eeafda5','original_source_sha256':original['source_sha256'],
            'code_hashes':code_hashes(),'analysis_hashes':analyses,'resource_sha256':resources,
            'batch_size':64,'schedule':tasks,
            'development_replay_sha256':hashlib.sha256((ROOT/'followup/results/development_replay.json').read_bytes()).hexdigest(),
            'replay':{'absolute_numeric_tolerance':1e-5,'actions':'exact','prompt_hashes':'exact',
                      'history':'Verify recomputed forecasts, then retain original committed decimals in subsequent public history.'},
            'expected':{'episodes':episodes,'decisions':decisions,'generations':generations,'real_test_windows':test_n},
            'statistics':{'bootstrap_world_draws':10000,'bootstrap_seed':91823,
             'synthetic_primary':'Two methods x two references x post-event24 and late-followup12 Brier: eight paired contrasts; two-sided 99.375% intervals.',
             'specificity':'Eight stable/change guards, +0.02 margin, upper 99.375% bounds, separate Bonferroni family.',
             'real_primary':'Native real data: mean Brier after 16-epoch warmup, averaged equally over five recording dates. Four paired date-level contrasts, two-sided 98.75% intervals.',
             'secondary':'Holm sign-flip tests assume symmetric paired differences. Components/stresses and real window/block sensitivities use descriptive 95% intervals.',
             'synthetic_success':'For each new method, both corruption endpoints improve over both references; post24 point reduction at least 10%; all four stable/change guards pass.',
             'native_real_success':'Upper paired date-level interval below zero versus both references.',
             'joint_success':'Both synthetic_success and native_real_success. No claim of broad field robustness from this alone.'},
            'illustrations':{'synthetic':'Primary drift worlds with faulty source A: nearest median segmented-minus-bed_recent post24 effect, seed tie-break.',
             'real':'Native test windows with a natural occupancy transition: nearest median segmented-minus-bed_recent after-warmup effect, window_id tie-break; also retain largest adverse effect.'}}
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'frozen':result['frozen_utc'],'expected':result['expected'],'code_hashes':result['code_hashes']},indent=2))


if __name__=='__main__': main()

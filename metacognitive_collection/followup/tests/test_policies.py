import gzip
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

from src.config import Scenario
from src.model import GenerativeModel, AGE_BINS
from src.simulator import Observation, World
from followup.data import RealData
from followup.policies import FollowupEpisode, Options, segment_update, segment_information, step

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason='CUDA required')


def model():
    instance = GenerativeModel.__new__(GenerativeModel)
    p = torch.empty((6,4,2,7), device='cuda')
    for z in (0,1):
        p[:,:,z,:] = .05 if z == 0 else .95
        for s in range(4): p[:,s,z,s+2] = .95 if z == 0 else .05
    instance.table = torch.stack((1-p,p), -1)
    return instance


def output(probability=50):
    return {'text': json.dumps({'state_one_percent':probability,'weights':[1]*14,'revision':'Evidence checked.','evidence':[]}),
            'finish_reason':'stop','batch_seconds':0.,'batch_size':1,'prompt_tokens':1,'output_tokens':1}


def test_original_baselines_match_recorded_study():
    p = json.loads((ROOT/'runtime/likelihoods/numeric_59609edbee5b9be9.json').read_text())['probabilities']
    m = model(); p = torch.tensor(p,device='cuda').reshape(6,4,2,7).clamp(1e-6,1-1e-6)
    m.table = torch.stack((1-p,p),-1)
    for method in ('feedback','bed_recent','bed_soft','fixed'):
        folders = sorted((ROOT/'runs/eval_primary').glob(f'*_{method}'))
        assert folders, 'Original records are required for baseline equivalence'
        summary = json.loads((folders[0]/'summary.json').read_text())
        e = FollowupEpisode(World(summary['world_seed'],summary['regime'],Scenario(**summary['config'])),method)
        with gzip.open(folders[0]/'agent.jsonl.gz','rt') as stream:
            for line in stream:
                old = json.loads(line); e.epoch=old['epoch']; e.receive()
                new,_ = step(e,m,old['generation'])
                assert new['view'] == old['view']
                assert new['action'] == old['action']
                torch.testing.assert_close(torch.tensor(new['belief'],device='cuda'),torch.tensor(old['belief'],device='cuda'),rtol=0,atol=2e-6)
                if new['action'] >= 0: e.request(new['action'],new['trace']['forecast_one'][new['action']],old['forecast_id'])


def test_pacing_protects_checks_and_hard_budgets():
    e = FollowupEpisode(World(42,'stable',Scenario(bed_half_life=4,feedback_gamma=0)),'paced')
    checks=[]
    for t in range(64):
        e.epoch=t;e.receive(); row,_=step(e,model(),output())
        if row['action']>=0: e.request(row['action'],row['trace']['forecast_one'][row['action']],str(t))
        if row['action']==3: checks.append(t)
        assert bool((e.resources>=0).all().item())
    assert len(checks)==4
    assert all(t>=release for t,release in zip(checks,(7,23,39,55)))
    assert checks[-1]>=55


def test_no_new_report_retains_base_belief():
    e=FollowupEpisode(World(43,'stable',Scenario()),'paced_no_pacing')
    step(e,model(),output())
    e.previous_belief=torch.zeros((2,7),device='cuda');e.previous_belief[1,0]=.9;e.previous_belief[0,0]=.1
    e.epoch=12
    row,_=step(e,model(),output(0))
    assert row['baseline_filter']['held_without_new_evidence']
    assert abs(row['base_belief'][1][0]-.9)<1e-6


def test_uniform_proposal_ablation_is_invariant():
    e=FollowupEpisode(World(42,'stable',Scenario()),'segmented_uniform')
    e.epoch=20
    e.observations=[Observation('A:10',0,10,1,2,0,.5,'x')]
    e.latest_generated=torch.rand((2,7),device='cuda');e.latest_generated/=e.latest_generated.sum()
    a,_=segment_update(e,model())
    e.latest_generated=torch.rand((2,7),device='cuda');e.latest_generated/=e.latest_generated.sum()
    b,_=segment_update(e,model())
    # CUDA scatter reductions can differ by a few FP32 ulps despite equal inputs.
    torch.testing.assert_close(a,b,rtol=0,atol=1e-7)


def test_temporal_programs_explain_coordinated_change():
    e=FollowupEpisode(World(42,'stable',Scenario()),'segmented_uniform')
    e.epoch=24
    for t,value in ((8,0),(9,0),(10,0),(20,1),(21,1),(22,1)):
        for s in range(3):
            e.observations.append(Observation(f'{s}:{t}',s,t*10,t,t+1,value,.5,f'{t}:{s}'))
    b,_=segment_update(e,model())
    assert b[1].sum().item()>.8
    info=segment_information(e,model())
    assert bool(torch.isfinite(info['joint']).all().item())
    assert bool((info['joint']>=info['world']-1e-6).all().item())
    torch.testing.assert_close(info['predictive'].sum(1),torch.ones(4,device='cuda'))


def test_real_windows_do_not_overlap_or_use_calibration():
    data=RealData();covered=set()
    for window in data.windows:
        indices=set(range(window['start_row'],window['stop_row']))
        assert not covered&indices
        covered|=indices
        assert len(indices)==64
        assert window['date']!='2017/12/22'
        assert window['split']==('development' if window['date']=='2017/12/23' else 'test')
    assert data.truth.is_cuda and data.encoded.is_cuda


def test_policies_do_not_read_private_truth():
    import inspect
    import followup.policies as policies
    code=inspect.getsource(policies)
    for forbidden in ('.world.onset','.world.fault_source','.world.state','.world.values','.world.evaluator'):
        assert forbidden not in code

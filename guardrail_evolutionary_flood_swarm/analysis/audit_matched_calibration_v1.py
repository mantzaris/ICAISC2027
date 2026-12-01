#!/usr/bin/env python3
"""Recompute matched intervals from retained arrays, without new datasets."""
import argparse,hashlib,json,math,os,random,subprocess,time
from pathlib import Path
import numpy as np
if not __debug__:raise RuntimeError('independent evidence audit requires assertions enabled; never use python -O')
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'work/bootstrap_matched_calibration_v1/run0'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def arrsha(v):return hashlib.sha256(np.ascontiguousarray(v,dtype='<f8').tobytes()).hexdigest()
def wilson(k,n):
    z=1.959963984540054;p=k/n;den=1+z*z/n
    mid=(p+z*z/(2*n))/den;rad=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0.,mid-rad),min(1.,mid+rad)]
def audit():
    began=time.monotonic();cpu=time.process_time();spec=read(RAW/'declaration.json');terminal=read(RAW/'result.json');receipt=read(ROOT/'data/manifests/bootstrap_matched_calibration_v1.json')
    assert terminal['status']=='completed_synthetic_sensitivity' and not terminal['failures']
    assert terminal['spec_sha256']==sha(RAW/'declaration.json')
    assert terminal['source_sha256']==receipt['source_sha256']==spec['source_sha256']
    assert receipt['source_commit']==terminal['source_commit']
    reference=lambda p:{'path':str(Path(p).resolve()),'sha256':sha(p)}
    assert receipt['declaration']==reference(RAW/'declaration.json')
    assert receipt['terminal_result']==reference(RAW/'result.json')
    expected_summaries={(h,margin,increment) for h,margin in spec['margins'].items() for increment in spec['increments_above_margin']}
    assert len(expected_summaries)==8
    repo=Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],cwd=ROOT,text=True).strip())
    for name,h in spec['source_sha256'].items():
        assert sha(RAW/'source'/name)==h
        data=subprocess.check_output(['git','show',terminal['source_commit']+':'+str((ROOT/name).relative_to(repo))],cwd=repo)
        assert hashlib.sha256(data).hexdigest()==h
    data=subprocess.check_output(['git','show',terminal['source_commit']+':'+str((ROOT/'analysis/bootstrap_matched_calibration_v1.json').relative_to(repo))],cwd=repo)
    assert data==(RAW/'declaration.json').read_bytes()
    assert (RAW/'source/src/gprme/__init__.py').read_bytes()==b'"""Pinned numerical replay package; no application imports."""\n'
    # Fresh deterministic resampling of retained arrays; no generator is invoked.
    rng=random.Random(7719);weights=np.zeros((10000,60,5),dtype=np.float64)
    for k in range(10000):
        block_counts=[0]*60;policy_counts=[0]*5
        for b in rng.choices(range(60),k=60):block_counts[b]+=1
        for p in rng.choices(range(5),k=5):policy_counts[p]+=1
        for b in range(60):
            for p in range(5):weights[k,b,p]=block_counts[b]*policy_counts[p]/300
    assert arrsha(weights.reshape(10000,300))==terminal['weight_sha256']
    summaries=[];maximum_delta=0.;epsilon=8*math.ulp(1.0)
    assert len(spec['scenarios'])==len(terminal['scenarios'])==len(receipt['scenarios'])==8
    for declaration,closed,compact in zip(spec['scenarios'],terminal['scenarios'],receipt['scenarios']):
        assert declaration['id']==closed['id']==compact['id'] and closed['status']=='completed'
        path=RAW/closed['path'];assert sha(path)==closed['sha256']
        row=read(path);raw=RAW/row['raw_scores']['path'];assert sha(raw)==row['raw_scores']['sha256']
        assert row['id']==declaration['id'] and row['simulation_seed']==compact['simulation_seed']==declaration['simulation_seed']
        assert compact['per_dataset_records']==reference(path) and compact['raw_scores']==reference(raw)
        assert [value['index'] for value in row['replicates']]==list(range(200))
        assert len(row['summaries'])==8 and {(value['hypothesis'],value['margin'],value['increment_above_margin']) for value in row['summaries']}==expected_summaries
        assert all(value['true_effect']==value['margin']+value['increment_above_margin'] and value['datasets']==200 for value in row['summaries'])
        assert closed['summaries']==row['summaries']
        with np.load(raw,allow_pickle=False) as stored:a=stored['a'];b=stored['b']
        assert a.shape==b.shape==(200,60,5,2) and np.isfinite(a).all() and np.isfinite(b).all()
        assert [arrsha(a),arrsha(b)]==row['scores_sha256']==compact['score_array_sha256']
        diff=a.mean(axis=3)-b.mean(axis=3);points=a.mean(axis=(1,2,3))-b.mean(axis=(1,2,3))
        bootstrap=diff.reshape(200,300)@weights.reshape(10000,300).T
        ordered=np.sort(bootstrap,axis=1)
        # Explicit type7 interpolation, independent of production quantile helper.
        endpoints=[]
        for probability in (.025,.975):
            rank=9999*probability;left=int(rank);fraction=rank-left
            endpoints.append(ordered[:,left]+fraction*(ordered[:,left+1]-ordered[:,left]))
        ci=np.column_stack(endpoints)
        stored_ci=np.array([r['unshifted_ci95'] for r in row['replicates']]);stored_points=np.array([r['unshifted_effect'] for r in row['replicates']])
        delta=float(max(np.max(np.abs(ci-stored_ci)),np.max(np.abs(points-stored_points))));maximum_delta=max(maximum_delta,delta);assert delta<1e-12
        coverage=int(np.sum((ci[:,0]<=0)&(ci[:,1]>=0)))
        for summary in row['summaries']:
            margin=summary['margin'];truth=summary['true_effect'];shifted=ci+truth
            supported=int(np.sum(shifted[:,0]>margin+epsilon));ruled=int(np.sum(shifted[:,1]<margin-epsilon))
            assert summary['covered']==coverage and summary['supported']==supported and summary['target_ruled_out']==ruled
            assert summary['inconclusive']==200-supported-ruled
            for field,count in [('coverage',coverage),('support',supported)]:
                assert summary[field+'_rate']==count/200
                assert np.allclose(summary[field+'_rate_mc95_wilson'],wilson(count,200),atol=1e-15,rtol=0)
            assert abs(summary['mean_interval_width']-float(np.mean(ci[:,1]-ci[:,0])))<1e-12
            assert abs(summary['mean_effect_bias']-float(points.mean()))<1e-12
        for field,increment in [('boundary_null',0),('alternative_plus_0_03',.03)]:
            source=next(s for s in row['summaries'] if s['hypothesis']=='H1' and s['increment_above_margin']==increment)
            assert all(source[k]==v for k,v in compact[field].items())
        summaries.append({'id':row['id'],'datasets':200,'coverage':coverage,'boundary_support':compact['boundary_null']['supported'],'alternative_support':compact['alternative_plus_0_03']['supported'],'maximum_absolute_arithmetic_difference':delta})
    return {'schema':1,'status':'passed_independent_retained_array_and_type7_reconciliation','analysis_sha256':sha(__file__),
      'raw_result_sha256':sha(RAW/'result.json'),'compact_receipt_sha256':sha(ROOT/'data/manifests/bootstrap_matched_calibration_v1.json'),
      'retained_datasets_reconciled':1600,'translated_summaries_reconciled':64,'new_datasets_generated':0,'source_commit':terminal['source_commit'],'weight_sha256':terminal['weight_sha256'],
      'maximum_absolute_arithmetic_difference':maximum_delta,'scenarios':summaries,'wall_seconds':time.monotonic()-began,'cpu_seconds':time.process_time()-cpu,
      'actual_model_requests':0,'policy_episodes':0,'empirical_power_gate_satisfied':False,'finite_five_policy_interval_qualified':False,
      'limits':['Audit recomputes existing arrays and summary arithmetic; it is not an additional independent calibration sample.',
        'The independent implementation uses the same pinned Python/NumPy numerical environment and retains all eight scenarios.',
        'Synthetic counts do not establish empirical study power, general coverage guarantees or a justified interval replacement.']}
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):assert os.environ.get(name)=='1'
    result=audit()
    with a.output.open('x') as f:json.dump(result,f,indent=2,sort_keys=True);f.write('\n')
    print(json.dumps({k:result[k] for k in ('status','retained_datasets_reconciled','maximum_absolute_arithmetic_difference','wall_seconds','cpu_seconds')}))
if __name__=='__main__':main()

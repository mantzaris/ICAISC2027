#!/usr/bin/env python3
"""Prospectively bounded synthetic sensitivity; never an empirical power gate."""
from __future__ import annotations
import argparse, hashlib, json, math, os, platform, random, time
from pathlib import Path
import numpy as np
from gprme.statistics import crossed_effect, margin_decision

ROOT=Path(__file__).resolve().parents[1]
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def array_sha(value): return hashlib.sha256(np.ascontiguousarray(value,dtype='<f8').tobytes()).hexdigest()
def write_new(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as stream:
        json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())

def bootstrap_weights(blocks,seeds_a,seeds_b,resamples,seed):
    """Exact Python-random choices/order used by production, no RNG approximation."""
    rng=random.Random(seed);a=np.empty((resamples,blocks*seeds_a));b=np.empty((resamples,blocks*seeds_b))
    for i in range(resamples):
        bc=np.bincount(rng.choices(range(blocks),k=blocks),minlength=blocks)
        ac=np.bincount(rng.choices(range(seeds_a),k=seeds_a),minlength=seeds_a)
        cc=np.bincount(rng.choices(range(seeds_b),k=seeds_b),minlength=seeds_b)
        a[i]=(bc[:,None]*ac[None,:]).ravel()/(blocks*seeds_a)
        b[i]=(bc[:,None]*cc[None,:]).ravel()/(blocks*seeds_b)
    return a,b

def optimized(a,b,weights):
    # a,b have dataset x block x policy seed x nested realization dimensions.
    aa=a.mean(axis=-1);bb=b.mean(axis=-1)
    effects=aa.reshape(len(a),-1)@weights[0].T-bb.reshape(len(b),-1)@weights[1].T
    point=aa.mean(axis=(1,2))-bb.mean(axis=(1,2))
    intervals=np.quantile(effects,[.025,.975],axis=1,method='linear').T
    return point,intervals

def production_result(a,b,resamples=10000,seed=7719):
    rows=[];comparator='CLASSICAL' if b.shape[1]==1 else 'ORDINARY_QD'
    for name,values in [('FULL',a),(comparator,b)]:
        for block in range(values.shape[0]):
            for policy in range(values.shape[1]):
                for realization in range(values.shape[2]):
                    rows.append(dict(method=name,suite='SYNTHETIC_CALIBRATION',block=block,seed=policy,
                        realization=realization,completion=float(values[block,policy,realization])))
    return crossed_effect(rows,'FULL',comparator,'SYNTHETIC_CALIBRATION',range(a.shape[0]),
        {'FULL':range(a.shape[1]),comparator:range(b.shape[1])},range(a.shape[2]),resamples,seed)

def verify_optimized(spec,weights):
    checks=[]
    for sb in (5,1):
        a=np.empty((60,5,2));b=np.empty((60,sb,2))
        for block in range(60):
            for seed in range(5):
                for r in range(2):a[block,seed,r]=.44+.001*block+.013*seed+.007*r
            for seed in range(sb):
                for r in range(2):b[block,seed,r]=.38+.0007*block+.009*seed-.004*r
        observed=production_result(a,b,spec['bootstrap']['resamples'],spec['bootstrap']['seed'])
        point,ci=optimized(a[None],b[None],weights[sb]);difference=max(abs(float(point[0])-observed['effect']),*(abs(float(ci[0,i])-observed['ci95'][i]) for i in range(2)))
        if difference>spec['arithmetic_tolerance']:raise AssertionError('optimized arithmetic differs from production')
        checks.append({'comparator_policy_seeds':sb,'production':observed,'optimized_effect':float(point[0]),'optimized_ci95':ci[0].tolist(),'maximum_absolute_difference':difference})
    return checks

def generate(scenario,count,blocks=60,seeds_a=5,realizations=2):
    rng=np.random.Generator(np.random.PCG64(scenario['simulation_seed']));sb=scenario['comparator_seeds']
    scales=scenario['halfwidths']
    def draw(shape,scale):return rng.uniform(-scale,scale,shape)
    common=draw((count,blocks,1,1),scales['shared_block'])+draw((count,blocks,1,realizations),scales['shared_nested'])
    result=[]
    for side,seeds in [('method',seeds_a),('comparator',sb)]:
        ps=scales['policy'] if side=='method' or sb>1 else 0
        if scenario['policy_distribution']=='centered_bernoulli_p0.2':
            policy=np.where(rng.random((count,1,seeds,1))<.2,1.,-.25)*ps
        else:policy=draw((count,1,seeds,1),ps)
        interaction=scales['policy_block'] if side=='method' or sb>1 else 0
        value=(.5+common+draw((count,blocks,1,1),scales['method_block'])+policy+
            draw((count,blocks,seeds,1),interaction)+draw((count,blocks,seeds,realizations),scales['residual']))
        result.append(value)
    return tuple(result)

def wilson(successes,count,z=1.959963984540054):
    if count<=0:return None
    p=successes/count;denom=1+z*z/count;mid=(p+z*z/(2*count))/denom
    radius=z*math.sqrt(p*(1-p)/count+z*z/(4*count*count))/denom
    return [max(0.,mid-radius),min(1.,mid+radius)]

def summarize(point,ci,margin,increment):
    # Translations reuse the SAME datasets/weights; never additional MC replicates.
    truth=margin+increment;p=point+truth;interval=ci+truth
    supported=int(np.count_nonzero(interval[:,0]>margin));covered=int(np.count_nonzero((interval[:,0]<=truth)&(interval[:,1]>=truth)))
    ruled_out=int(np.count_nonzero(interval[:,1]<margin));n=len(point)
    return {'margin':margin,'true_effect':truth,'increment_above_margin':increment,'datasets':n,
        'supported':supported,'support_rate':supported/n,'support_rate_mc95_wilson':wilson(supported,n),
        'covered':covered,'coverage_rate':covered/n,'coverage_rate_mc95_wilson':wilson(covered,n),
        'target_ruled_out':ruled_out,'inconclusive':n-supported-ruled_out,
        'mean_interval_width':float(np.mean(interval[:,1]-interval[:,0])),
        'mean_effect_bias':float(np.mean(p-truth)),
        'within_1e_minus_12_of_support_boundary':int(np.count_nonzero(np.abs(interval[:,0]-margin)<=1e-12))}

def deterministic_boundaries(spec):
    rows=[]
    for margin in spec['margins'].values():
        # Deliberately include exact mathematical equality represented in binary floats.
        a=np.full((60,5,2),.5+margin);b=np.full((60,1,2),.5)
        result=production_result(a,b,spec['bootstrap']['resamples'],spec['bootstrap']['seed'])
        decision=margin_decision(result,margin)
        rows.append({'margin':margin,'mathematical_true_effect':margin,'production':result,
            'decision':decision,'expected_exact_arithmetic_decision':'inconclusive',
            'arithmetic_boundary_passed':decision=='inconclusive','population_random_draws':0})
    return rows

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--spec',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    spec=json.loads(args.spec.read_text());assert spec['status']=='prospectively_declared_synthetic_only'
    for name,value in spec['source_sha256'].items():
        if sha(ROOT/name)!=value:raise ValueError('source changed: '+name)
    if args.output.exists():raise ValueError('exclusive new output required; never overwrite failed calibration')
    for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
        if os.environ.get(name)!='1':raise ValueError('one CPU thread requires '+name+'=1')
    if os.environ.get('CUDA_VISIBLE_DEVICES')!='':raise ValueError('CUDA must be disabled')
    started=time.monotonic();started_cpu=time.process_time();args.output.mkdir(parents=True)
    result={'schema':1,'evidence_class':'synthetic_statistical_calibration_not_empirical_power',
        'status':'running','spec_sha256':sha(args.spec),'source_sha256':spec['source_sha256'],
        'environment':{'python':platform.python_version(),'numpy':np.__version__,'cpu_threads':1,'CUDA_VISIBLE_DEVICES':''},
        'scenarios':[],'failures':[],'limitations':spec['limitations'],'actual_model_requests':0,'held_out_outcomes_accessed':False}
    # Retain exact source/spec bytes; no dependence on later mutable main.
    copied=args.output/'source';copied.mkdir()
    for name in spec['source_sha256']:
        target=copied/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/name).read_bytes())
    (args.output/'declaration.json').write_bytes(args.spec.read_bytes())
    try:
        weights={sb:bootstrap_weights(60,5,sb,spec['bootstrap']['resamples'],spec['bootstrap']['seed']) for sb in (5,1)}
        result['weight_sha256']={str(sb):[array_sha(w) for w in value] for sb,value in weights.items()}
        result['arithmetic_verification']=verify_optimized(spec,weights)
        result['deterministic_boundary_checks']=deterministic_boundaries(spec)
        for scenario in spec['scenarios']:
            if time.monotonic()-started>spec['maximum_wall_seconds']:
                result['failures'].append({'scenario':scenario['id'],'error':'prospective_time_budget_exhausted_before_scenario'});continue
            try:
                a,b=generate(scenario,spec['datasets_per_scenario'])
                max_effect=max(spec['margins'].values())+max(spec['increments_above_margin'])
                if min(a.min()+min(spec['margins'].values()),b.min())<0 or max(a.max()+max_effect,b.max())>1:raise ValueError('bounded score generator escaped [0,1]')
                point,ci=optimized(a,b,weights[scenario['comparator_seeds']])
                row={'id':scenario['id'],'status':'completed','simulation_seed':scenario['simulation_seed'],
                    'scores_sha256':[array_sha(a),array_sha(b)],'replicates':[{'index':i,'unshifted_effect':float(point[i]),'unshifted_ci95':ci[i].tolist()} for i in range(len(point))],
                    'summaries':[dict(hypothesis=h,**summarize(point,ci,margin,increment)) for h,margin in spec['margins'].items() for increment in spec['increments_above_margin']]}
                write_new(args.output/(scenario['id']+'.json'),row);result['scenarios'].append({'id':scenario['id'],'path':scenario['id']+'.json','sha256':sha(args.output/(scenario['id']+'.json')),'status':'completed','summaries':row['summaries']})
            except Exception as error:result['failures'].append({'scenario':scenario['id'],'error':type(error).__name__,'detail':str(error)})
        boundary_failed=any(not row['arithmetic_boundary_passed'] for row in result['deterministic_boundary_checks'])
        result['status']='completed_with_arithmetic_boundary_failures' if boundary_failed else 'completed_synthetic_calibration'
        if result['failures']:result['status']='incomplete_with_retained_failures'
        result['arithmetic_boundary_failures']=sum(not row['arithmetic_boundary_passed'] for row in result['deterministic_boundary_checks'])
        result['empirical_power_gate_satisfied']=False
    except BaseException as error:
        result['status']='failed_with_retained_evidence';result['failures'].append({'stage':'pre_simulation_or_outer','error':type(error).__name__,'detail':str(error)})
        raise
    finally:
        result['elapsed_wall_seconds']=time.monotonic()-started;result['process_cpu_seconds']=time.process_time()-started_cpu
        result['source_hashes_unchanged']=all(sha(ROOT/name)==value for name,value in spec['source_sha256'].items())
        write_new(args.output/'result.json',result)
        print(json.dumps({k:result.get(k) for k in ('status','elapsed_wall_seconds','arithmetic_boundary_failures','failures')}))
if __name__=='__main__':main()

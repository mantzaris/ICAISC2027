#!/usr/bin/env python3
"""Prospective matched-panel Monte Carlo sensitivity; synthetic evidence only."""
from __future__ import annotations
import argparse,hashlib,json,math,os,platform,random,subprocess,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import gprme.statistics as estimator
import gprme.search as quantiles
ANCHOR=b'"""Pinned numerical replay package; no application imports."""\n'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def array_sha(value):return hashlib.sha256(np.ascontiguousarray(value,dtype='<f8').tobytes()).hexdigest()
def write_new(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as stream:
        json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
def need(ok,message):
    if not ok:raise ValueError(message)

def weights(blocks,policies,resamples,seed):
    """Production RNG draws blocks then one shared ordered replicate map."""
    rng=random.Random(seed);result=np.empty((resamples,blocks*policies))
    for i in range(resamples):
        bc=np.bincount(rng.choices(range(blocks),k=blocks),minlength=blocks)
        pc=np.bincount(rng.choices(range(policies),k=policies),minlength=policies)
        result[i]=(bc[:,None]*pc[None,:]).ravel()/(blocks*policies)
    return result

def optimized(a,b,w):
    aa=a.mean(axis=-1);bb=b.mean(axis=-1)
    replicates=(aa-bb).reshape(len(a),-1)@w.T
    return aa.mean(axis=(1,2))-bb.mean(axis=(1,2)),np.quantile(replicates,[.025,.975],axis=1,method='linear').T

def production(a,b,resamples=10000,seed=7719):
    # Distinct numeric policy IDs prove pairing comes from an explicit map.
    rows=[];ids={'FULL':list(range(a.shape[1])),'ORDINARY_QD':list(range(100,100+b.shape[1]))}
    for method,values in [('FULL',a),('ORDINARY_QD',b)]:
        for block in range(values.shape[0]):
            for index,policy in enumerate(ids[method]):
                for nested in range(values.shape[2]):
                    rows.append({'method':method,'suite':'SYNTHETIC_MATCHED','block':block,'seed':policy,'realization':nested,'completion':float(values[block,index,nested])})
    return estimator.crossed_effect(rows,'FULL','ORDINARY_QD','SYNTHETIC_MATCHED',range(a.shape[0]),ids,range(a.shape[2]),resamples,seed,
        matched_policy_seeds=list(zip(ids['FULL'],ids['ORDINARY_QD'])))

def verify_arithmetic(spec,w):
    bcount=spec['paired_blocks'];pcount=spec['policy_pairs'];nested=spec['nested_realizations'];checks=[]
    for kind in ('nonconstant','shared_factor_cancellation','margin_boundary'):
        b,p,r=np.indices((bcount,pcount,nested))
        a=.44+.001*b+.013*p+.007*r
        other=.38+.0007*b+.009*p-.004*r
        if kind=='shared_factor_cancellation':other=a-.03
        elif kind=='margin_boundary':a=np.full_like(a,.55);other=np.full_like(other,.5)
        actual=production(a,other,spec['bootstrap']['resamples'],spec['bootstrap']['seed'])
        point,ci=optimized(a[None],other[None],w)
        delta=max(abs(point[0]-actual['effect']),*(abs(ci[0,i]-actual['ci95'][i]) for i in range(2)))
        need(delta<=spec['arithmetic_tolerance'],'optimized matched arithmetic differs from registered production')
        checks.append({'fixture':kind,'maximum_absolute_difference':float(delta),'production':actual,'optimized_effect':float(point[0]),'optimized_ci95':ci[0].tolist()})
    return checks

def generate(scenario,count,blocks=60,policies=5,nested=2):
    """Bounded conditional-bank random effects, never fitted to study outcomes."""
    rng=np.random.Generator(np.random.PCG64(scenario['simulation_seed']));h=scenario['halfwidths']
    def draw(shape,scale):return rng.uniform(-scale,scale,shape)
    common=draw((count,blocks,1,1),h['shared_block'])+draw((count,blocks,1,nested),h['shared_nested'])
    shared_policy=draw((count,1,policies,1),h['shared_panel'])
    shared_interaction=draw((count,blocks,policies,1),h['shared_panel_block'])
    sides=[]
    for loading in (1.,scenario['comparator_shared_loading']):
        if scenario['independent_policy_distribution']=='centered_bernoulli_p0.2':
            individual=np.where(rng.random((count,1,policies,1))<.2,1.,-.25)*h['independent_policy']
        else:individual=draw((count,1,policies,1),h['independent_policy'])
        sides.append(.5+common+loading*(shared_policy+shared_interaction)+individual+
            draw((count,blocks,1,1),h['method_block'])+draw((count,blocks,policies,1),h['independent_policy_block'])+
            draw((count,blocks,policies,nested),h['residual']))
    return tuple(sides)

def wilson(successes,count,z=1.959963984540054):
    p=successes/count;denom=1+z*z/count;middle=(p+z*z/(2*count))/denom
    radius=z*math.sqrt(p*(1-p)/count+z*z/(4*count*count))/denom
    return [max(0.,middle-radius),min(1.,middle+radius)]

def summarize(point,ci,margin,increment):
    truth=margin+increment;shifted=ci+truth
    decisions=[estimator.margin_decision({'ci95':row.tolist()},margin) for row in shifted]
    # Statistical coverage retains inclusive mathematical interval endpoints;
    # the eight-ULP rule applies only to the registered decision classification.
    covered=int(np.count_nonzero((ci[:,0]<=0)&(ci[:,1]>=0)))
    supported=decisions.count('supported');n=len(point)
    return {'margin':margin,'true_effect':truth,'increment_above_margin':increment,'datasets':n,
        'supported':supported,'support_rate':supported/n,'support_rate_mc95_wilson':wilson(supported,n),
        'covered':covered,'coverage_rate':covered/n,'coverage_rate_mc95_wilson':wilson(covered,n),
        'target_ruled_out':decisions.count('target_ruled_out'),'inconclusive':decisions.count('inconclusive'),
        'mean_interval_width':float(np.mean(ci[:,1]-ci[:,0])),'mean_effect_bias':float(np.mean(point))}

def validate(spec):
    need(spec['schema']=='gprme.matched_bootstrap_calibration.v1' and spec['status']=='prospectively_declared_synthetic_only','prospective synthetic declaration required')
    need((spec['paired_blocks'],spec['policy_pairs'],spec['nested_realizations'],spec['datasets_per_scenario'])==(60,5,2,200),'registered Monte Carlo dimensions changed')
    need(spec['bootstrap']=={'resamples':10000,'seed':7719,'quantile':'R_type7'},'registered bootstrap changed')
    need(spec['margins']=={'H1':.05,'H2':.02,'H3':.03,'G1':-.02} and spec['increments_above_margin']==[0.,.03],'registered margins/translations changed')
    need(len(spec['scenarios'])==8 and len({s['id'] for s in spec['scenarios']})==8 and len({s['simulation_seed'] for s in spec['scenarios']})==8,'eight unique prospectively seeded scenarios required')
    need(spec['numerical_environment']=={'python':platform.python_version(),'numpy':np.__version__,'random_module_sha256':sha(random.__file__)},'declared numerical runtime differs')
    for module,name in ((estimator,'src/gprme/statistics.py'),(quantiles,'src/gprme/search.py')):
        need(Path(module.__file__).resolve()==(ROOT/name).resolve(),'numerical package import shadowed exact source root')
    for name,value in spec['source_sha256'].items():need(sha(ROOT/name)==value,'declared source changed: '+name)
    return True

def committed_inputs(spec_path,spec):
    repo=Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],cwd=ROOT,text=True).strip())
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    for path in [spec_path.resolve()]+[ROOT/name for name in spec['source_sha256']]:
        data=subprocess.check_output(['git','show',commit+':'+str(path.relative_to(repo))],cwd=repo)
        need(hashlib.sha256(data).hexdigest()==sha(path),'exact declaration/source must be committed before calibration draws')
    return commit

def capture(output,spec_path,spec):
    for name,value in spec['source_sha256'].items():
        target=output/'source'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/name).read_bytes())
        need(sha(target)==value,'source changed during capture')
    (output/'source/src/gprme/__init__.py').write_bytes(ANCHOR)
    (output/'declaration.json').write_bytes(spec_path.read_bytes())

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--spec',type=Path,required=True);parser.add_argument('--output',type=Path)
    parser.add_argument('--stage',choices=('check','run'),default='check');parser.add_argument('--execute',action='store_true');parser.add_argument('--replay-of',type=Path);args=parser.parse_args()
    spec=json.loads(args.spec.read_text());validate(spec)
    if args.stage=='check':print(json.dumps({'status':'verified_no_calibration_draws','actual_model_requests':0}));return
    need(args.execute,'explicit execution required after reviewed source/declaration commit')
    output=args.output or Path(spec['output_directory']);need(not output.exists(),'exclusive output required; retained failures are never overwritten')
    if args.replay_of is None:
        need(output.resolve()==Path(spec['output_directory']).resolve(),'initial calibration uses its declared output only')
        commit=committed_inputs(args.spec,spec)
    else:
        original=args.replay_of.resolve();prior=json.loads((original/'result.json').read_text())
        need(ROOT==original/'source','replay must execute the captured source CLI')
        need(prior['spec_sha256']==sha(args.spec) and prior['source_sha256']==spec['source_sha256'],'replay declaration/source differs')
        need((ROOT/'src/gprme/__init__.py').read_bytes()==ANCHOR,'archived package anchor changed')
        need(Path(spec['project_root'])/'work' in output.resolve().parents,'replay output must remain ignored project work')
        commit=prior['source_commit']
    for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):need(os.environ.get(name)=='1','one CPU thread requires '+name+'=1')
    need(os.environ.get('CUDA_VISIBLE_DEVICES')=='','CUDA must be disabled')
    output.mkdir(parents=True);capture(output,args.spec,spec)
    started=time.monotonic();cpu=time.process_time()
    result={'schema':1,'status':'running','evidence_class':'synthetic_matched_factor_sensitivity_not_empirical_power','spec_sha256':sha(args.spec),
        'source_sha256':spec['source_sha256'],'source_commit':commit,'replay_of':str(args.replay_of) if args.replay_of else None,
        'environment':{'python':platform.python_version(),'numpy':np.__version__,'cpu_threads':1,'CUDA_VISIBLE_DEVICES':''},
        'scenarios':[],'failures':[],'limitations':spec['limitations'],'actual_model_requests':0,'held_out_outcomes_accessed':False,
        'empirical_power_gate_satisfied':False,'finite_five_policy_interval_qualified':False}
    try:
        w=weights(60,5,10000,7719);result['weight_sha256']=array_sha(w)
        result['arithmetic_verification']=verify_arithmetic(spec,w)
        for scenario in spec['scenarios']:
            if time.monotonic()-started>spec['maximum_wall_seconds']:
                result['failures'].append({'scenario':scenario['id'],'error':'declared_time_budget_exhausted_before_scenario'});continue
            try:
                a,b=generate(scenario,200)
                need(min(a.min()+min(spec['margins'].values()),b.min())>=0 and max(a.max()+.08,b.max())<=1,'bounded scenario escaped fraction scores; no clipping')
                raw=output/(scenario['id']+'.npz');np.savez_compressed(raw,a=a,b=b)
                point,ci=optimized(a,b,w)
                row={'id':scenario['id'],'simulation_seed':scenario['simulation_seed'],'scores_sha256':[array_sha(a),array_sha(b)],
                    'raw_scores':{'path':raw.name,'sha256':sha(raw)},'replicates':[{'index':i,'unshifted_effect':float(point[i]),'unshifted_ci95':ci[i].tolist()} for i in range(len(point))],
                    'summaries':[dict(hypothesis=h,**summarize(point,ci,margin,increment)) for h,margin in spec['margins'].items() for increment in spec['increments_above_margin']]}
                target=output/(scenario['id']+'.json');write_new(target,row)
                result['scenarios'].append({'id':scenario['id'],'status':'completed','path':target.name,'sha256':sha(target),'raw_scores':row['raw_scores'],'summaries':row['summaries']})
            except Exception as error:result['failures'].append({'scenario':scenario['id'],'error':type(error).__name__,'detail':str(error)})
        result['status']='completed_synthetic_sensitivity' if not result['failures'] else 'incomplete_with_retained_failures'
    except BaseException as error:
        result['status']='failed_with_retained_evidence';result['failures'].append({'stage':'outer','error':type(error).__name__,'detail':str(error)});raise
    finally:
        result['elapsed_wall_seconds']=time.monotonic()-started;result['process_cpu_seconds']=time.process_time()-cpu
        result['source_hashes_unchanged']=all(sha(ROOT/name)==value for name,value in spec['source_sha256'].items())
        write_new(output/'result.json',result)
        print(json.dumps({k:result[k] for k in ('status','elapsed_wall_seconds','process_cpu_seconds','failures')}))
if __name__=='__main__':main()

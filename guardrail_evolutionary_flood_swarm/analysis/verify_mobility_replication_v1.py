#!/usr/bin/env python3
"""Independent arithmetic and artifact check for the closed fresh replication."""
import argparse,hashlib,json,math
from pathlib import Path
from collections import Counter,defaultdict
from statistics import fmean
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def means(rows,phase,variant,controller='generative',field='completion'):
    g=defaultdict(list)
    for r in rows:
        if (r['phase'],r['variant'],r['controller'])==(phase,variant,controller):g[str(r['world_seed'])].append(r[field])
    return {k:fmean(v) for k,v in g.items()}
def compare(a,b,c,scope,offset):
    assert set(a)==set(b);keys=sorted(a);d=np.array([a[k]-b[k] for k in keys])
    samples=np.random.default_rng(scope['bootstrap_seed']+offset).choice(d,size=(scope['bootstrap_draws'],len(d))).mean(axis=1)
    assert keys==c['worlds'] and np.allclose(d,c['world_differences'],atol=1e-13,rtol=0)
    assert math.isclose(float(d.mean()),c['mean'],abs_tol=1e-13)
    assert np.allclose(np.quantile(samples,[.025,.975]),c['ci95_percentile'],atol=1e-13,rtol=0)
    assert math.isclose(float(np.quantile(samples,.05)),c['one_sided_95_lower'],abs_tol=1e-13)
    assert [c[k] for k in ('positive','zero','negative')]==[int((d>0).sum()),int((d==0).sum()),int((d<0).sum())]
def verify(bundle):
    cfg=read(bundle/'configuration.json');rp=Path(cfg['run_root'])/'analysis/results.json';r=read(rp);scope=read(cfg['protocol']['path']);rows=r['records']
    assert r['status']=='all_declared_rows_independently_audited' and r['stage']=='evaluation'
    assert len(rows)==352 and Counter(x['controller'] for x in rows)=={'generative':224,'conventional':128}
    assert len({(x['world_id'],x['variant'],x['controller'],x['generation_repeat']) for x in rows})==352
    assert set(scope['evaluation_seeds'])=={x['world_seed'] for x in rows} and len(scope['evaluation_seeds'])==32
    original_cfg=read(ROOT/'work/execution_evidence_v1/evaluation0/configuration.json')
    for name in ('world.py','engine.py','schema.py','evidence_resilience.py','execution_evidence.py','runtime_policy.py'):
        assert cfg['worker_contract']['source_sha256'][name]==original_cfg['worker_contract']['source_sha256'][name],name
    assert cfg['worker_contract']['execution']==original_cfg['worker_contract']['execution']
    for key,policy in cfg['policies'].items():assert policy['genome_sha256']==original_cfg['policies'][key]['genome_sha256']
    assert not set(scope['evaluation_seeds'])&set(read(original_cfg['protocol']['path'])['evaluation_seeds'])

    for x in rows:
        assert math.isclose(x['completion'],x['weighted_numerator']/x['weighted_denominator'],abs_tol=1e-14)
        assert sha(x['result_path'])==x['result_sha256'] and x['mobility_interface_verified']
        assert x['structural_violations']==0 and x['costs']['requests']==(x['controller']=='generative')
    get=lambda p,v,f='completion':means(rows,p,v,field=f)
    compare(get('primary','certificate_compact'),get('primary','complete_compact'),r['primary_compact_contrast'],scope,0)
    compare(means(rows,'primary','certificate_compact','conventional'),means(rows,'primary','complete_compact','conventional'),r['conventional_radio_contrast'],scope,2)
    literal=get('generous','complete_literal','output_tokens');compact=get('generous','complete_compact','output_tokens')
    compare({w:1-compact[w]/literal[w] for w in literal},{w:0 for w in literal},r['encoding_token_reduction'],scope,3)
    compare(get('generous','complete_compact'),get('generous','complete_literal'),r['encoding_generous_service_difference'],scope,4)
    compare(get('generous','complete_literal','request_seconds'),get('generous','complete_compact','request_seconds'),r['encoding_latency_saving_seconds'],scope,5)
    primary=[x for x in rows if x['phase']=='primary' and x['controller']=='generative'];exposure=sum(x['prunable_records']>0 for x in primary)/len(primary)
    assert exposure==r['mechanism_exposure']
    for variant in ('complete_compact','certificate_compact'):
        gen=fmean(get('generous',variant).values());cpu=fmean(means(rows,'generous',variant,'conventional').values())
        value=r['generous_service'][variant]
        assert math.isclose(gen,value['generative'],abs_tol=1e-14) and math.isclose(cpu,value['conventional'],abs_tol=1e-14)
        assert (value['ratio'] is None if cpu==0 else math.isclose(gen/cpu,value['ratio'],abs_tol=1e-14))
    useful=all(v['ratio'] is not None and v['ratio']>=.8 for v in r['generous_service'].values())
    h1=r['primary_compact_contrast']['one_sided_95_lower']>.05 and exposure>=.8 and useful
    h2=h1 and r['encoding_token_reduction']['one_sided_95_lower']>.2 and r['encoding_generous_service_difference']['one_sided_95_lower']>-.05
    assert r['hypothesis_decisions']['H1_compact_certificate_gain_over_0_05']==h1
    assert r['hypothesis_decisions']['H2_compact_output_saving_over_0_20_without_service_loss']==h2
    assert r['primary_literal_contrast'] is None
    pilot=read(cfg['pilot_results']['path']);assert sha(cfg['pilot_results']['path'])==cfg['pilot_results']['sha256']
    assert len(pilot['records'])==18 and pilot['physical_costs']['requests']==10 and pilot['pilot_gate']['passed']
    for r0 in (r,pilot):
        for key in ('requests','gpu_seconds','input_tokens','output_tokens','cpu_seconds','wall_seconds'):
            assert math.isclose(sum(x['costs'][key] for x in r0['records']),r0['physical_costs'][key],abs_tol=1e-7)
    original=read(ROOT/'work/mobility_replication_v1/preserved_inputs.json');unchanged=[]
    for x in original:
        if '/manuscript/' in x['path'] or '/figures/' in x['path'] or 'execution_evidence_fidelity' in x['path'] or 'execution_evidence_v1/evaluation0' in x['path']:
            assert sha(x['path'])==x['sha256'];unchanged.append(x)
    return {'status':'fresh_replication_arithmetic_and_preserved_publication_verified','main_worlds':32,'main_episodes':352,'pilot_episodes':18,'model_calls':234,'contrasts_recomputed':5,'hypothesis_decisions':r['hypothesis_decisions'],'preserved_artifacts_checked':len(unchanged),'results':{'path':str(rp),'sha256':sha(rp)},'training':0}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();result=verify(a.bundle.resolve())
    with a.out.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result,indent=2))

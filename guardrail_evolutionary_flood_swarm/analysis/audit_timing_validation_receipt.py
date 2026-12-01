#!/usr/bin/env python3
"""Independently join the closed panel and reconstruct its predeclared paired screen."""
import argparse,hashlib,json,math,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def need(v,s):
    if not v:raise ValueError(s)
def close(a,b):return math.isclose(a,b,abs_tol=1e-12,rel_tol=1e-12)
def quantile(a,p):
    a=sorted(a);h=(len(a)-1)*p;k=int(h)
    return a[k]+(h-k)*(a[min(k+1,len(a)-1)]-a[k])
def audit(directory):
    run=Path(directory).resolve();m=read(run/'manifest.json');c=read(run/'configuration.json');a=read(run/'analysis.json')
    need(m['status']=='completed_panel_unanalyzed' and len(m['jobs'])==24,'whole closed panel required')
    need(sha(run/'manifest.json')==a['panel_manifest_sha256'],'closed panel hash')
    need(sha(run/'configuration.json')==m['configuration_sha256']==a['configuration_sha256'],'configuration hash')
    need(sha(run/'analyze_timing_validation.py')==c['analysis_sha256']==a['analysis_sha256'],'frozen analysis hash')
    need(a['latency_calibrated_global'] is False and a['confirmatory'] is False,'scope escalation')
    need(c['acceptance']['symmetric_margins']=={'completion_bias':.02,'request_relative_bias':.10,'late_fraction_bias':.02},'prospective margins changed')
    need(c['acceptance']['bootstrap_replicates']==20000,'prospective resample count')
    expected={(w['seed'],mode) for w in c['worlds'] for mode in ('wall_clock','calibrated')}
    need(len(expected)==24 and {(r['seed'],r['mode']) for r in a['cases']}==expected and len(a['cases'])==24,'complete unique analyzed cases')
    bykey={};costs={'actual_physical_calls':0,'actual_gpu_seconds':0.,'actual_gpu_energy_joules':0.};hashes={}
    for case,job in zip(a['cases'],m['jobs']):
        d=Path(job['directory']);metric=read(d/'metrics.json');meter=read(d/'telemetry.json')
        need(job['status']=='completed' and job['returncode']==0 and (case['seed'],case['mode'])==(job['seed'],job['mode']),'job/case identity')
        need(sha(d/'manifest.json')==job['manifest_sha256']==case['manifest_sha256'],'episode manifest')
        for key in ('completion','valid_tasks','late_plans'):need(case[key]==metric[key],'metric '+key)
        need(case['requests']==metric['model_requests'] and close(case['late_fraction'],metric['late_plans']/max(1,metric['decision_requests'])),'request/late denominator')
        need(close(case['allocated_gpu_seconds'],meter['allocated_gpu_seconds']) and close(case['gpu_energy_joules'],meter['gpu_energy_joules']),'stage allocation')
        bykey[case['seed'],case['mode']]=case
        for key,value in [('actual_physical_calls',case['requests']),('actual_gpu_seconds',case['allocated_gpu_seconds']),('actual_gpu_energy_joules',case['gpu_energy_joules'])]:costs[key]+=value
        hashes[str(d.relative_to(ROOT))+'/manifest.json']=sha(d/'manifest.json')
    pairs=[]
    for w in c['worlds']:
        x=bykey[w['seed'],'calibrated'];y=bykey[w['seed'],'wall_clock']
        pairs.append({'seed':w['seed'],'regime':w['regime'],'completion_bias':x['completion']-y['completion'],'request_relative_bias':(x['requests']-y['requests'])/max(1,y['requests']),'late_fraction_bias':x['late_fraction']-y['late_fraction']})
    need(pairs==a['pairs'],'paired estimands')
    strata={regime:[p for p in pairs if p['regime']==regime] for regime in sorted({p['regime'] for p in pairs})}
    need(len(strata)==4 and all(len(v)==3 for v in strata.values()),'four strata with three independent worlds each')
    gates={}
    for offset,(key,margin) in enumerate(c['acceptance']['symmetric_margins'].items()):
        rng=random.Random(c['acceptance']['bootstrap_seed']+offset);draws=[]
        for _ in range(20000):
            terms=[]
            for rows in strata.values():terms.append(sum(rows[rng.randrange(3)][key] for _ in range(3))/3)
            draws.append(sum(terms)/4)
        ci=[quantile(draws,.05),quantile(draws,.95)]
        g={'mean':sum(p[key] for p in pairs)/12,'approximate_90_percent_ci':ci,'margin':margin,'passed':ci[0]>=-margin and ci[1]<=margin}
        need(g==a['gates'][key],'independent bootstrap '+key);gates[key]=g
    need(all(close(v,a[k]) for k,v in costs.items()),'total complete stage costs')
    passed=all(g['passed'] for g in gates.values());need(passed==a['screen_passed'],'screen conjunction')
    return {'schema':1,'status':'closed_fixed_policy_timing_panel_independently_reconciled','confirmatory':False,'directory':str(run),'analysis_sha256':sha(run/'analysis.json'),'frozen_analysis_code_sha256':sha(run/'analyze_timing_validation.py'),'configuration_sha256':sha(run/'configuration.json'),'panel_manifest_sha256':sha(run/'manifest.json'),'kernel_sha256':a['kernel_sha256'],'audit_code_sha256':sha(__file__),'case_manifest_sha256':hashes,'gates':gates,'screen_passed':passed,'latency_calibrated_global':False,**costs,'limitations':['Approximate 90% stratified paired-world bootstrap screen with only three worlds per regime; not a high-precision equivalence proof.','Fixed policy, eight bodies and development worlds only; not search-genome/schema/scale/process/native effect validation.','All 24 cases and physical calls included; no post-outcome tuning, optional extra worlds or automatic retest.','Frozen primary analysis additionally reconstructs task evidence, exact request/WAL/context/usage, virtual queues and device telemetry. This receipt independently checks joins and statistical/cost arithmetic.']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);x=p.parse_args();result=audit(x.run)
    with x.out.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:result[k] for k in ('status','gates','screen_passed','actual_physical_calls','actual_gpu_seconds','actual_gpu_energy_joules')},indent=2))

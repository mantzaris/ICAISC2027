#!/usr/bin/env python3
"""Frozen world-paired development fidelity screen; never changes a latency kernel."""
import argparse,collections,hashlib,json,math,random
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def rows(p):return [json.loads(l) for l in Path(p).read_text().splitlines()]
def require(value,why):
    if not value:raise AssertionError(why)
def percentile(xs,p):
    xs=sorted(xs);x=(len(xs)-1)*p;i=math.floor(x);j=math.ceil(x);return xs[i]+(x-i)*(xs[j]-xs[i])
def summarize(values):return {'n':len(values),'mean':sum(values)/len(values),'p50':percentile(values,.5),'p95':percentile(values,.95),'max':max(values)} if values else {'n':0,'mean':None,'p50':None,'p95':None,'max':None}
def intervals(pairs,key,replicates,seed):
    rng=random.Random(seed);groups=collections.defaultdict(list)
    for p in pairs:groups[p['regime']].append(p[key])
    require(len(groups)==4 and all(len(v)==3 for v in groups.values()),'balanced12-world panel')
    draws=[]
    for _ in range(replicates):draws.append(sum(sum(rng.choice(groups[r]) for _ in range(3))/3 for r in sorted(groups))/4)
    return [percentile(draws,.05),percentile(draws,.95)]
def analyze(directory):
    d=Path(directory);c=read(d/'configuration.json');m=read(d/'manifest.json')
    require(m['status']=='completed_panel_unanalyzed' and len(m['jobs'])==24,'all24 completed cases required')
    require(sha(d/'configuration.json')==m['configuration_sha256'] and sha(__file__)==c['analysis_sha256'],'prospective config/analysis pin')
    require(sha(d/'genome.json')==c['genome_file_sha256'] and sha(d/'latency_kernel.json')==c['kernel_file_sha256'],'fixed genome/kernel')
    for name,h in m['source_sha256'].items():require(sha(d/'source/gprme'/name)==h,'frozen source bytes '+name)
    require(sha(d/'audit_panel_integration.py')==c['service_auditor_sha256'],'frozen service auditor')
    from audit_panel_integration import recompute_service,digest
    from gprme.world import development_world
    cases=[];bykey={};windows=[]
    for job in m['jobs']:
        run=Path(job['directory']);manifest=read(run/'manifest.json');metrics=read(run/'metrics.json');meter=read(run/'telemetry.json')
        require(job['status']=='completed' and sha(run/'manifest.json')==job['manifest_sha256'],'completed case hash')
        require(manifest['status']==metrics['status']=='completed' and manifest['model_revision_verified'] and not manifest['confirmatory'],'live terminal provenance')
        require(manifest['source_file_sha256']==m['source_sha256'],'common frozen source')
        for name,h in manifest['artifact_sha256'].items():require(sha(run/name)==h,'artifact '+name)
        require(sha(run/'genome.json')==c['genome_file_sha256'] and manifest['installation_sha256']==c['installation_sha256'],'common genome/installation')
        args=manifest['arguments'];require((args['seed'],args['regime'],args['timing_mode'])==(job['seed'],job['regime'],job['mode']),'world/mode identity')
        require(metrics['physics_steps']==1800 and metrics['structural_violations']==0 and metrics['unfinished_requests']==0,'physics/drain invariants')
        require(not any(metrics[k] for k in ['execution_errors','infrastructure_errors','policy_errors']),'execution errors')
        events=rows(run/'events.stream.jsonl');network=rows(run/'network.stream.jsonl')
        world=development_world(job['seed'],8,job['regime']);tasks=[vars(t) for t in world.tasks]
        completed,service_audit=recompute_service(events,network,world,tasks,read(run/'genome.json'))
        numerator=sum(t['weight'] for t in tasks if t['id'] in completed);denominator=sum(t['weight'] for t in tasks)
        require(metrics['weighted_numerator']==numerator and metrics['weighted_denominator']==denominator and metrics['completion']==numerator/denominator and metrics['valid_tasks']==len(completed),'independent task/evidence reconstruction')
        require(metrics['late_plans']==sum(e['kind']=='plan_rejected' and e['reason']=='late plan' for e in events),'independent late count')
        telemetry=rows(run/'telemetry.stream.jsonl');require(all(v['gpu_uuid']=='GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf' for v in telemetry),'selected GPU identity')
        require(all(a['wall_seconds']<b['wall_seconds'] for a,b in zip(telemetry,telemetry[1:])),'telemetry order')
        require(math.isclose((telemetry[-1]['total_energy_mj']-telemetry[0]['total_energy_mj'])/1000,meter['gpu_energy_joules'],abs_tol=1e-7),'independent board energy')
        require(math.isclose(meter['wall_end']-meter['wall_start'],meter['allocated_gpu_seconds'],abs_tol=1e-7),'allocation scope')
        raw=rows(run/'model_raw.stream.jsonl');life=rows(run/'model_lifecycle.stream.jsonl');comp=rows(run/'completions.stream.jsonl')
        wal={v['request_id']:v for v in life if v['event']=='dispatch_intent'};submitted={v['request_id']:v for v in life if v['event']=='submitted'};complete={v['request_id']:v for v in comp}
        require(len(raw)==len(wal)==len(submitted)==len(complete)==metrics['model_requests']<=96,'request settlement')
        tokens=[0,0];service=[];physical_queue=[];physical=[]
        for v in raw:
            rid=v['request_id'];request=json.loads(v['request_body']);require(v['status']=='completed' and v['server_request'],'failed or unknown physical work')
            require(hashlib.sha256(v['request_body'].encode()).hexdigest()==v['request_body_sha256'] and wal[rid]['request_body']==v['request_body'],'exact request/WAL')
            require(request==v['request'] and json.loads(request['messages'][1]['content'])==v['context']==submitted[rid]['context'],'private request context')
            require(v['request_contract']['revision']=='private_plan_v4' and request['max_tokens']==192 and request['temperature']==.7 and request['top_p']==.8 and request['top_k']==20 and request['chat_template_kwargs']=={'enable_thinking':False},'runtime serving contract')
            for j,key in enumerate(['prompt_tokens','completion_tokens']):require(v[key]==v['response']['usage'][key]==complete[rid][key],'usage');tokens[j]+=v[key]
            require(v['local_prompt_tokens']<=3904 and v['completion_tokens']<=192,'token cap')
            require(meter['wall_start']<=v['start_wall']<=v['dispatch_wall']<v['end_wall']<=meter['wall_end'],'meter chronology')
            service.append(v['end_wall']-v['dispatch_wall']);physical_queue.append(v['dispatch_wall']-v['start_wall']);physical.extend([(v['dispatch_wall'],1),(v['end_wall'],-1)])
        require(tokens==[metrics['prompt_tokens'],metrics['completion_tokens']],'total tokens')
        active=0
        for _,delta in sorted(physical):active+=delta;require(0<=active<=2,'max physical concurrency')
        require(active==0,'unfinished physical work')
        virtual=[v for v in life if v['event']=='virtual_inference_scheduled'];require(len(virtual)==(len(raw) if job['mode']=='calibrated' else 0),'virtual schedule coverage')
        if virtual:
            from gprme.timing import EmpiricalLatencyKernel
            kernel=EmpiricalLatencyKernel.read(d/'latency_kernel.json',c['kernel_sha256']);release=[0.,0.]
            rawbyid={v['request_id']:v for v in raw}
            for v in virtual:
                r=rawbyid[v['request_id']];require(v['kernel_sha256']==c['kernel_sha256'] and v['context_sha256']==digest(r['context']) and v['submitted_sim_time']==r['context']['time'] and v['known_prompt_tokens']==r['local_prompt_tokens'],'virtual/raw context and timing joins')
                service_draw,bucket,idx=kernel.draw(v['known_prompt_tokens'],args['timing_seed'],v['request_id']);server=min(range(2),key=lambda i:(release[i],i));start=max(v['submitted_sim_time'],release[server]);finish=start+service_draw;release[server]=finish;due=round(math.ceil((finish-1e-10)/.1)*.1,8)
                require(math.isclose(v['virtual_queue_seconds'],start-v['submitted_sim_time'],abs_tol=1e-10),'virtual queue duration')
                ready=complete[v['request_id']]['ready_time'];require(ready is None or ready+1e-9>=due,'response used before assigned virtual time')
                require((v['prompt_bucket'],v['sample_index'],v['virtual_server'],v['sampled_service_seconds'],v['raw_completion_sim_time'],v['available_sim_time'],v['server_release_after'])==(bucket,idx,server,service_draw,finish,due,list(release)),'registered virtual queue recurrence')
        windows.append([meter['wall_start'],meter['wall_end']])
        case={'seed':job['seed'],'regime':job['regime'],'mode':job['mode'],'completion':metrics['completion'],'valid_tasks':metrics['valid_tasks'],'requests':len(raw),'late_plans':metrics['late_plans'],'late_fraction':metrics['late_plans']/max(1,metrics['decision_requests']),'prompt_tokens':tokens[0],'completion_tokens':tokens[1],'allocated_gpu_seconds':meter['allocated_gpu_seconds'],'gpu_energy_joules':meter['gpu_energy_joules'],'service_seconds':summarize(service),'physical_queue_seconds':summarize(physical_queue),'modeled_queue_seconds':summarize([v['virtual_queue_seconds'] for v in virtual]),'pending_at_horizon':metrics['requests_pending_at_horizon'],'prompt_buckets':dict(collections.Counter(min(3,v['local_prompt_tokens']//1024) for v in raw)),'manifest_sha256':job['manifest_sha256'],'independent_service_audit':service_audit}
        cases.append(case);bykey[job['seed'],job['mode']]=case
    require(all(a[1]<b[0] for a,b in zip(windows,windows[1:])),'GPU windows overlap')
    pairs=[]
    for w in c['worlds']:
        wall=bykey[w['seed'],'wall_clock'];cal=bykey[w['seed'],'calibrated']
        pairs.append({'seed':w['seed'],'regime':w['regime'],'completion_bias':cal['completion']-wall['completion'],'request_relative_bias':(cal['requests']-wall['requests'])/max(1,wall['requests']),'late_fraction_bias':cal['late_fraction']-wall['late_fraction']})
    gates={}
    for i,(key,margin) in enumerate(c['acceptance']['symmetric_margins'].items()):
        ci=intervals(pairs,key,c['acceptance']['bootstrap_replicates'],c['acceptance']['bootstrap_seed']+i)
        gates[key]={'mean':sum(p[key] for p in pairs)/12,'approximate_90_percent_ci':ci,'margin':margin,'passed':ci[0]>=-margin and ci[1]<=margin}
    passed=all(g['passed'] for g in gates.values())
    result={'schema':1,'status':'fixed_policy_development_screen_passed' if passed else 'fixed_policy_development_equivalence_not_demonstrated','confirmatory':False,'configuration_sha256':m['configuration_sha256'],'analysis_sha256':sha(__file__),'panel_manifest_sha256':sha(d/'manifest.json'),'kernel_sha256':c['kernel_sha256'],'cases':cases,'pairs':pairs,'gates':gates,'screen_passed':passed,'latency_calibrated_global':False,'scope':c['scope'],'actual_physical_calls':sum(v['requests'] for v in cases),'actual_gpu_seconds':sum(v['allocated_gpu_seconds'] for v in cases),'actual_gpu_energy_joules':sum(v['gpu_energy_joules'] for v in cases),'no_automatic_retest':True}
    with (d/'analysis.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:result[k] for k in ['status','gates','actual_physical_calls','actual_gpu_seconds','actual_gpu_energy_joules']},indent=2))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);analyze(p.parse_args().directory)

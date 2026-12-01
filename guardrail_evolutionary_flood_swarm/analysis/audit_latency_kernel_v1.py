#!/usr/bin/env python3
"""Independently rederive the closed service fit; never calls a model or validates transfer."""
import collections,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def read(p): return json.loads(Path(p).read_text())
def rows(p): return [json.loads(l) for l in Path(p).read_text().splitlines()]
def require(v,msg):
    if not v: raise AssertionError(msg)
def near(a,b,msg): require(math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-8),msg)
def main():
    kp=ROOT/'data/manifests/latency_kernel_v1.json';k=read(kp)
    require(k['evidence_class']=='measured_pilot_fit_unvalidated' and not k['exclusions'],'fit must remain unvalidated, all registered completed responses included')
    spec=read(ROOT/'configs/calibrated_inference_v1.json');require(k['serving_contract']==spec['serving_contract'],'fixed service contract')
    allraw=[];sources=[];all_intervals=[]
    for si,s in enumerate(k['sources']):
        d=Path(s['directory']);m=read(d/'manifest.json');r=rows(s['raw_path'])
        require(sha(d/'manifest.json')==s['manifest_sha256'] and sha(s['raw_path'])==s['raw_sha256'],'source hash')
        require(m['status']=='completed' and m['model_revision_verified'] and not m['confirmatory'],'live closed development source')
        require(m['installation_sha256']==spec['installation_sha256'],'installation')
        for name,h in m['artifact_sha256'].items(): require(sha(d/name)==h,'artifact checksum '+name)
        life=rows(d/'model_lifecycle.stream.jsonl');sub={v['request_id']:v for v in life if v['event']=='submitted'};wal={v['request_id']:v for v in life if v['event']=='dispatch_intent'}
        require(len(r)==len(sub)==len(wal) and len({v['request_id'] for v in r})==len(r),'dispatch/terminal one-to-one')
        tokens=[0,0];intervals=[]
        for v in r:
            rid=v['request_id'];request=json.loads(v['request_body']);reply=v['response']
            require(v['status']=='completed' and v['server_request'],'all physical calls settled')
            require(digest(request)==digest(v['request']) and hashlib.sha256(v['request_body'].encode()).hexdigest()==v['request_body_sha256'],'exact request bytes')
            require(wal[rid]['request_body']==v['request_body'] and sub[rid]['context']==v['context']==json.loads(request['messages'][1]['content']),'WAL/private context')
            for key,expected in [('model',spec['serving_contract']['model']),('max_tokens',192),('temperature',.7),('top_p',.8),('top_k',20),('chat_template_kwargs',{'enable_thinking':False})]: require(request[key]==expected,'serving '+key)
            require(v['request_contract']['revision']=='private_plan_v4','wire revision')
            require(v['start_wall']<=v['dispatch_wall']<v['end_wall'],'request chronology')
            for i,key in enumerate(['prompt_tokens','completion_tokens']): require(v[key]==reply['usage'][key],'usage settlement');tokens[i]+=v[key]
            require(v['local_prompt_tokens']==v['prompt_tokens']<=3904 and v['completion_tokens']<=192,'known token/cap equality')
            intervals += [(v['dispatch_wall'],1),(v['end_wall'],-1)]
        active=peak=0
        for _,change in sorted(intervals): active+=change;peak=max(peak,active);require(0<=active<=2,'physical concurrency')
        require(active==0,'unsettled physical work')
        meter_path=d/('telemetry_summary.json' if si==2 else 'telemetry.json');meter=read(meter_path)
        telemetry=rows(d/('telemetry.jsonl' if si==2 else 'telemetry.stream.jsonl'))
        require(all(v['gpu_uuid']=='GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf' for v in telemetry),'selected GPU')
        require(all(meter['wall_start']<=v['start_wall']<v['end_wall']<=meter['wall_end'] for v in r),'meter covers calls')
        near(meter['wall_end']-meter['wall_start'],meter['allocated_gpu_seconds'],'allocated interval')
        near((telemetry[-1]['total_energy_mj']-telemetry[0]['total_energy_mj'])/1000,meter['gpu_energy_joules'],'counter energy')
        all_intervals.append([meter['wall_start'],meter['wall_end']]);allraw.append(r)
        sources.append({'directory':str(d),'manifest_sha256':s['manifest_sha256'],'physical_calls':len(r),'prompt_tokens':tokens[0],'completion_tokens':tokens[1],'peak_physical_concurrency':peak,'allocated_gpu_seconds':meter['allocated_gpu_seconds'],'gpu_energy_joules':meter['gpu_energy_joules']})
    require(all(a[1]<b[0] for a,b in zip(all_intervals,all_intervals[1:])),'source windows overlap')
    workload=rows(Path(k['sources'][2]['directory'])/'workload.jsonl');require(len(workload)==160,'fixed supplementary count')
    byid={v['request_id']:v for v in allraw[2]}
    sourcebyhash={s['manifest_sha256']:allraw[i] for i,s in enumerate(k['sources'][:2])}
    for e in workload:
        v=byid[e['request_id']];orig=sourcebyhash[e['source']['manifest_sha256']][e['source']['line']-1]
        require(orig['request_id']==e['source']['request_id'] and digest(orig['context'])==e['source_context_sha256'],'original context provenance')
        require(v['context']==e['context'] and digest(e)==v['workload_entry_sha256'] and digest(e['context'])==e['context_sha256'],'workload receipt')
        context=dict(e['context']);padding=context.pop('calibration_service_only_padding',None)
        require(context==orig['context'],'private context changed by saturation construction')
        require((padding is None)==(e['context_class']=='recorded_private'),'synthetic saturation label')
        require(e['lower']<=e['known_prompt_tokens']==v['local_prompt_tokens']<e['upper'],'prospective bucket')
    expected=collections.defaultdict(list)
    for si,r in enumerate(allraw):
        for line,v in enumerate(r,1):
            lo,hi=next((lo,hi) for lo,hi in zip(spec['fit']['prompt_bucket_edges'],spec['fit']['prompt_bucket_edges'][1:]) if lo<=v['local_prompt_tokens']<hi)
            expected[f'prompt_{lo}_{hi-1}'].append((v['end_wall']-v['dispatch_wall'],v['dispatch_wall']-v['start_wall'],{'source':si,'line':line,'request_id':v['request_id'],'context_class':v.get('calibration_context_class','recorded_private')}))
    buckets=[]
    for b in k['buckets']:
        e=expected.pop(b['id']);require(len(e)>=20,'coverage')
        require(b['service_seconds']==[v[0] for v in e] and b['observed_worker_queue_seconds']==[v[1] for v in e] and b['record_refs']==[v[2] for v in e],'exact fit sample reconstruction')
        require(b['context_classes']==[v[2]['context_class'] for v in e],'fit context classes')
        buckets.append({'id':b['id'],'count':len(e),'context_classes':dict(collections.Counter(b['context_classes'])),'mean_service_seconds':sum(b['service_seconds'])/len(e)})
    require(not expected and sum(len(r) for r in allraw)==340,'all340 responses retained')
    result={'schema':1,'status':'independently_audited_measured_fit_not_validated','confirmatory':False,'analysis_sha256':sha(__file__),'kernel_sha256':hashlib.sha256(kp.read_text().strip().encode()).hexdigest(),'kernel_file_sha256':sha(kp),'physical_calls_during_audit':0,'sources':sources,'buckets':buckets,'supplement_distinct_contexts':len({e['context_sha256'] for e in workload}),'limitations':['80 supplementary high-prompt contexts contain artificial service-only padding; no reachable-memory or task evidence.','Repeated low-bucket contexts, server caching and schema complexity may affect measured service.','Two qualification worlds plus service workload fit no independent timing equivalence claim.','Observed GPU intervals are allocated wall time, energy is whole selected board, not host-system electricity.']}
    out=ROOT/'data/manifests/latency_kernel_v1_audit.json'
    with out.open('x') as f: json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({'status':result['status'],'sources':sources,'buckets':buckets},indent=2))
if __name__=='__main__':main()

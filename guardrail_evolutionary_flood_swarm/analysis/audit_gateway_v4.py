#!/usr/bin/env python3
"""Independent closed 503 episode accounting from nested bytes and hash-chain events."""
import argparse,collections,gzip,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def audit(directory):
    manifest=json.loads((directory/'manifest.json').read_text());metrics=json.loads((directory/'metrics.json').read_text())
    assert manifest['status']=='completed_controlled_gateway_fault' and manifest['confirmatory'] is False
    for name,value in manifest['artifact_sha256'].items():assert sha(directory/name)==value
    gateway=directory/'gateway';final=json.loads((gateway/'gateway_final.json').read_text());summary=json.loads((directory/'gateway_summary.json').read_text())
    assert sha(gateway/'gateway_final.json')==summary['final_manifest_sha256']
    for name,value in final['artifacts_sha256'].items():assert sha(gateway/name)==value
    rows=[];previous='0'*64
    for i,line in enumerate((gateway/'gateway.events.jsonl').read_text().splitlines()):
        record=json.loads(line);r=record['payload'];assert r['sequence']==i and r['previous_sha256']==previous
        assert hashlib.sha256(canonical(r)).hexdigest()==record['sha256'];previous=record['sha256'];rows.append(r)
    assert previous==final['last_event_sha256']
    armed=[r for r in rows if r['event']=='armed'];assert len(armed)==1;armed=armed[0]
    assert armed['outage_start']==armed['episode_start']+50 and armed['outage_end']==armed['episode_start']+80
    per=collections.defaultdict(dict)
    for r in rows:
        if 'attempt' in r:
            assert r['event'] not in per[r['attempt']];per[r['attempt']][r['event']]=r
    raw=[json.loads(x) for x in gzip.open(directory/'model_raw.jsonl.gz','rt')]
    raw_by_hash={r['request_body_sha256']:r for r in raw};assert len(raw_by_hash)==len(raw)
    injected=[];forwarded=[];post=[];inputs=outputs=0;admission=[]
    for attempt,events in per.items():
        req=events['request_retained'];body=(gateway/req['path']).read_bytes();h=hashlib.sha256(body).hexdigest()
        assert h==req['body_sha256'] and len(body)==req['bytes']
        r=raw_by_hash[h];assert r['request_body'].encode()==body and json.loads(body)==r['request']
        admitted=events['admitted'];t=admitted['admitted']-armed['episode_start'];admission.append(t)
        assert abs(t-admitted['episode_seconds'])<1e-9 and admitted['inject_503']==(50<=t<80)
        terminal=events['terminal'];delivered=events['client_response_written'];assert terminal['status']==delivered['status']
        if admitted['inject_503']:
            assert 'forward_intent' not in events and 'upstream_response' not in events
            assert events['injected_503']['forwarded'] is False and terminal['status']==503
            assert r['status']!='completed';injected.append(r['request_id'])
        else:
            assert events['forward_intent']['body_sha256']==h and 'injected_503' not in events
            response=events['upstream_response'];assert response['status']==terminal['status']==200
            response_bytes=(gateway/response['path']).read_bytes();envelope=json.loads(response_bytes)
            assert hashlib.sha256(response_bytes).hexdigest()==response['body_sha256']==delivered['body_sha256']
            assert envelope==r['response'] and envelope['usage']==response['usage']
            inputs+=envelope['usage']['prompt_tokens'];outputs+=envelope['usage']['completion_tokens'];forwarded.append(r['request_id'])
            if t>=80:post.append(r['request_id'])
    assert len(per)==len(raw)==metrics['http_attempts']==metrics['decision_requests']==96
    assert len(forwarded)==metrics['model_requests']==metrics['model_completions']==32
    assert len(injected)==64 and set(injected)==set(summary['injected_request_ids'])
    assert {e['request'] for e in metrics['infrastructure_errors']}==set(injected)
    assert all(e['type']=='HTTPError' and '503' in e['message'] for e in metrics['infrastructure_errors'])
    assert metrics['prompt_tokens']==inputs and metrics['completion_tokens']==outputs
    assert metrics['physics_steps']==1800 and metrics['structural_violations']==metrics['unfinished_requests']==0
    assert metrics['engine_status']=='infrastructure_failed' and metrics['valid_tasks']==metrics['weighted_numerator']==0
    assert metrics['weighted_denominator']==28 and metrics['issued_tasks']==16
    assert summary['upstream_work_or_usage_unknown_attempts']==[] and summary['automatic_retry_allowed'] is False
    trace=[json.loads(x) for x in gzip.open(directory/'trajectories.jsonl.gz','rt')]
    assert len(trace)==180 and trace[-1]['time']==180
    telemetry=json.loads((directory/'telemetry.json').read_text())
    assert metrics['gpu_seconds']==telemetry['allocated_gpu_seconds'] and metrics['gpu_energy_joules']==telemetry['gpu_energy_joules']
    return {'status':'passed_independent_raw_gateway_audit','confirmatory':False,'directory':str(directory),
       'manifest_sha256':sha(directory/'manifest.json'),'gateway_final_sha256':sha(gateway/'gateway_final.json'),
       'audit_source_sha256':sha(Path(__file__)),'http_attempts':len(raw),'physical_model_requests':len(forwarded),
       'injected_503':len(injected),'unknown_model_work':0,'post_outage_forwarded_requests':len(post),
       'last_request_admission_seconds':max(admission),'input_tokens':inputs,'output_tokens':outputs,
       'physics_steps':1800,'valid_tasks':0,'denominator':28,'gpu_seconds':metrics['gpu_seconds'],
       'board_energy_joules':metrics['gpu_energy_joules'],
       'interpretation':'Declared interruption completed. Fast rejected decisions exhausted unchanged request budgets before the outage ended; no post-outage inference recovery was demonstrated. No GPU/server crash was injected.',
       'scope':'Every retained nested artifact, hash-chain event, exact request/response byte join, injection interval, physical forward and client outcome, complete usage, fixed task denominator, full physics trace and telemetry.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,default=ROOT/'work/gateway_503/v4-seed100-attempt0');p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=audit(a.directory)
    with a.out.open('x') as f:json.dump(r,f,indent=2);f.write('\n')
    print(json.dumps(r,indent=2))

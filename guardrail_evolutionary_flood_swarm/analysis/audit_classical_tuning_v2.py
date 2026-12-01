#!/usr/bin/env python3
"""Recompute development tuning selection from source-bound raw evidence."""
import hashlib
import gzip
import importlib.util
import json
import math
from pathlib import Path
import sys

PROJECT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(path):
    compact=json.loads(path.read_text());root=Path(compact['directory'])
    assert sha(root/'result.json')==compact['result_sha256']
    assert sha(root/'manifest.json')==compact['manifest_sha256']
    manifest=json.loads((root/'manifest.json').read_text());result=json.loads((root/'result.json').read_text())
    assert manifest['confirmatory'] is False
    for rel,expected in manifest['source_hashes'].items():
        if rel.startswith('src/gprme/'):
            assert sha(root/'source'/rel.removeprefix('src/'))==expected
    name='gprme_tuning_audit_'+manifest['source_digest'][:12]
    spec=importlib.util.spec_from_file_location(name,root/'source/gprme/__init__.py',submodule_search_locations=[str(root/'source/gprme')])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    from importlib import import_module
    worldmod=import_module(name+'.world')
    rows=[]
    expected_jobs={(json.dumps(c,sort_keys=True),s['seed'],s['regime']) for c in manifest['configuration']['configurations'] for s in manifest['configuration']['worlds']}
    seen=set()
    for row in result['rows']:
        d=Path(row['path']);job=json.loads((d/'job.json').read_text())
        key=(json.dumps(job['config'],sort_keys=True),job['scenario']['seed'],job['scenario']['regime'])
        assert key in expected_jobs and key not in seen;seen.add(key)
        for filename,record in row['raw'].items():
            assert sha(d/filename)==record['sha256'] and (d/filename).stat().st_size==record['bytes']
        event_file=d/'events.jsonl'
        if event_file.exists(): lines=event_file.read_text().splitlines()
        else:
            with gzip.open(d/'events.jsonl.gz','rt') as stream:lines=stream.read().splitlines()
        events=[json.loads(x) for x in lines]
        observations={e['id']:e for e in events if e['kind']=='observation'}
        assert len(observations)==sum(e['kind']=='observation' for e in events)
        w=worldmod.development_world(job['scenario']['seed'],8,job['scenario']['regime'])
        tasks={t.id:t for t in w.tasks};successes=[e for e in events if e['kind']=='valid_task']
        assert len(successes)==len({e['task'] for e in successes})
        for e in successes:
            t=tasks[e['task']];when=e['time'];assert t.release<=when<=t.deadline+1e-9 and e['gateway']==t.gateway
            obs=[observations[oid] for oid in e['observations']]
            assert len({o['sensor'] for o in obs})>=t.sources
            for o in obs:
                assert o['sensor']=='s'+o['host'][1:] and o['modality']==t.modality
                assert t.release<=o['acquired']<=when and when-o['acquired']<=t.max_age+1e-9
                assert math.dist((o['x'],o['y']),(t.x,t.y))<=2
                truth=.4+.15*math.sin(o['x']/9+o['acquired']/60)+.1*math.cos(o['y']/8-o['acquired']/45)
                assert abs(o['value']-truth)<=.06
        numerator=sum(tasks[e['task']].weight for e in successes);denominator=sum(t.weight for t in tasks.values())
        m=row['metrics'];assert m['status']=='completed' and m['physics_steps']==1800
        assert m['weighted_numerator']==numerator and m['weighted_denominator']==denominator
        assert abs(m['completion']-numerator/denominator)<1e-12
        assert m['model_requests']==m['prompt_tokens']==m['completion_tokens']==m['structural_violations']==0
        rows.append({'config':job['config'],'scenario':job['scenario'],'completion':numerator/denominator,
                     'valid_tasks':len(successes),'cpu_seconds':row['cpu_seconds']})
    assert seen==expected_jobs and len(rows)==len(expected_jobs)
    scores=[]
    for c in manifest['configuration']['configurations']:
        rr=[r for r in rows if r['config']==c]
        scores.append({'config':c,'mean_completion':sum(r['completion'] for r in rr)/len(rr),
                       'mean_cpu_seconds':sum(r['cpu_seconds'] for r in rr)/len(rr),
                       'config_sha256':hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()})
    scores.sort(key=lambda r:(-r['mean_completion'],r['mean_cpu_seconds'],r['config_sha256']))
    assert scores[0]['config']==compact['selected']['config']
    for a,b in zip(scores,compact['scores']):
        for k in a:assert a[k]==b[k]
    return {'status':'passed','confirmatory':False,'episodes':len(rows),'input_sha256':sha(path),
            'source_digest':manifest['source_digest'],'selected':scores[0],'all_configuration_scores':scores,
            'cpu_seconds':sum(r['cpu_seconds'] for r in rows),'audit_source_sha256':sha(Path(__file__)),
            'scope':'Raw checksums, retained exact source, task acquisition/freshness/location/truth/distinct sensors, all denominators and declared tuning selection',
            'limits':['Does not independently replay network/contact physics.','Common48-world development training only; independent validation and comparator selection still required.']}
if __name__=='__main__':
    path=Path(sys.argv[1]);result=audit(path);out=path.with_name(path.stem+'_audit.json')
    with out.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({'status':result['status'],'episodes':result['episodes'],'output':str(out)}))

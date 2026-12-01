#!/usr/bin/env python3
"""Independent audit of the closed24-call exploration-v4 pilot; never calls the model."""
import argparse,collections,hashlib,importlib,importlib.util,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(x) for x in p.read_text().splitlines()]
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,message):
    if not ok:raise AssertionError(message)
def typed(x):return {'triggers':sorted(x['triggers']),'memory':{v['store']:{'order':v['order'],'limit':v['limit']} for v in x['memory']},'message_priorities':x['message_priorities']}
def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args();root=args.run.resolve()
    result=read(root/'result.json');manifest=read(root/'manifest.json');config=read(root/'configuration.json');parent=read(root/'parent.json');feedback=read(root/'training_feedback.json')
    require(result['status']=='completed_mutation_diversity_pilot' and result['error'] is None and not result['cleanup_errors'],'terminal pilot completion')
    for name,value in result['artifact_sha256'].items():require(sha(root/name)==value,'artifact '+name)
    require(config==manifest['configuration'] and digest(parent)==manifest['parent_sha256'],'configuration/parent binding')
    require(digest(manifest['source_sha256'])==result['source_digest']==manifest['source_digest'],'source digest')
    for name,value in manifest['source_sha256'].items():
        path=root/'source'/name.removeprefix('src/') if name.startswith('src/') else root/'configuration.json' if name.startswith('configs/') else root/Path(name).name
        require(sha(path)==value,'frozen source '+name)
    package='_mutation_exploration_v4_audit_frozen';source=root/'source/gprme';spec=importlib.util.spec_from_file_location(package,source/'__init__.py',submodule_search_locations=[str(source)]);mod=importlib.util.module_from_spec(spec);sys.modules[package]=mod;spec.loader.exec_module(mod)
    schema=importlib.import_module(package+'.schema');policy=importlib.import_module(package+'.mutation_policy');mutation=importlib.import_module(package+'.mutation')
    store=policy.TrainingFeedbackStore('private_plan_v4',historical_contracts=('private_plan_v3',));store.register(ROOT/config['feedback_candidate_directory'],ROOT/config['feedback_job_directory']);require(store.for_parent(parent)==feedback,'TRAIN feedback provenance')
    require(digest(feedback)==manifest['training_feedback_sha256'],'feedback digest')
    journal=mutation.audit_mutation_journal(root/'mutation_journal');require(journal['status']=='settled' and journal==result['journal_audit'],'WAL audit')
    terminal=rows(root/'mutation_journal/terminal.jsonl');life=rows(root/'mutation_journal/lifecycle.jsonl');proposals=rows(root/'proposals.jsonl')
    require(len(terminal)==len(proposals)==24 and [r['index'] for r in proposals]==list(range(24)),'fixed complete schedule')
    dispatch={r['attempt_id']:r for r in life if r['event']=='dispatch_intent'};settled={r['attempt_id']:r for r in life if r['event']=='terminal'};submitted={r['attempt_id']:r for r in life if r['event']=='submitted'}
    require(len(life)==72 and len(dispatch)==len(settled)==len(submitted)==24,'one submitted/dispatch/terminal per attempt')
    operator=read(root/'operator_snapshot_contract.json')
    require(operator['sampling']=={'temperature':1.0,'top_p':1.0,'top_k':-1} and operator['operator_revision']=='training_feedback_delta_v4','operator snapshot sampling')
    require(read(root/'mutation_journal/manifest.json')['operator_snapshot_contract']==operator,'journal operator snapshot')
    variants={};families={f:{'counts':collections.Counter(),'genomes':set(),'execution':set()} for f in ('typed','text')};tokens=[0,0];allocation=0;windows=[]
    for i,(r,proposal) in enumerate(zip(terminal,proposals)):
        aid=r['attempt_id'];family=('typed','text')[i%2];delta=json.loads(r['raw_completion']);child=json.loads(canonical(parent));field=delta['field']
        if field=='memory':
            require(set(delta)=={'field','store','order','limit'},'exact memory edit fields')
            at=next(j for j,v in enumerate(child['memory']) if v['store']==delta['store']);child['memory'][at]={k:delta[k] for k in ('store','order','limit')}
        else:
            require(set(delta)=={'field','value'} and field in ('triggers','message_priorities','delegation','replication','plan'),'exact replacement fields');child[field]=delta['value']
        try:child=schema.compile_runtime_genome(child)
        except ValueError as error:
            child=None;changes=[];status='invalid_delta';independent={'status':status,'family':family,'error':str(error)}
            require('compiled_genome' not in r,'invalid delta acquired compiled child')
        else:
            require(child==r['compiled_genome'] and digest(child)==r['compiled_genome_sha256'],'independent trusted edit application')
            changes=sorted(k for k in parent if parent[k]!=child[k]);allowed={'typed':{'triggers','memory','message_priorities'},'text':{'delegation','replication','plan'}}[family]
            status='identity_proposal' if not changes else 'wrong_mutation_family' if not set(changes)<=allowed else 'no_executable_typed_edit' if family=='typed' and typed(parent)==typed(child) else 'eligible'
            independent={'status':status,'family':family,'changed_fields':changes,'parent_sha256':digest(parent),'child_sha256':digest(child),'executable_typed_sha256':digest(typed(child)) if family=='typed' and status=='eligible' else None}
        require(proposal['disposition']==independent==r['proposal_disposition'],'independent mutation disposition')
        require(r['operator_snapshot_contract']==operator and r['mutation_contract']['operator_snapshot_sha256']==digest(operator) and r['mutation_contract']['sampling']==operator['sampling'],'per-attempt sampling snapshot binding')
        require(proposal['proposal']['metadata']==r and proposal['proposal']['raw']==r['raw_completion'],'proposal/immutable terminal join')
        require(settled[aid]['record']==r and settled[aid]['record_sha256']==digest(r),'terminal seal')
        require(dispatch[aid]['request_body']==r['request_body'] and hashlib.sha256(r['request_body'].encode()).hexdigest()==r['request_body_sha256']==dispatch[aid]['request_body_sha256'],'dispatch body')
        body=json.loads(r['request_body']);user=json.loads(body['messages'][1]['content']);require(body==r['request'] and body['seed']==46000+i and body['temperature']==1.0 and body['top_p']==1.0 and body['top_k']==-1,'request seed/body')
        require(user['parent']==parent and user['proposal_index']==i and user['family']==family and user['feedback_sha256']==digest(feedback),'submitted parent/family/feedback')
        require(dispatch[aid]['training_feedback']==r['training_feedback']==feedback and submitted[aid]['parent_hash']==digest(parent),'dispatch feedback and parent')
        require(r['server_request'] and r['status']=='completed' and r['finish_reason']=='stop','actual completed untruncated call')
        require(r['response']['choices'][0]['message']['content']==r['raw_completion'],'raw response changed')
        for k,key in enumerate(('prompt_tokens','completion_tokens')):
            require(r[key]==r['response']['usage'][key] and 0<r[key]<=(3072 if k==0 else 1024),'observed usage/caps');tokens[k]+=r[key]
        near=lambda a,b:math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-7)
        require(near(r['accounting']['gpu_seconds'],r['end_wall']-r['start_wall']) and near(proposal['proposal']['gpu_seconds'],r['accounting']['gpu_seconds']),'request allocation');allocation+=r['accounting']['gpu_seconds'];windows.append((r['start_wall'],r['end_wall']))
        families[family]['counts'][status]+=1
        if status=='eligible':families[family]['genomes'].add(digest(child));families[family]['execution'].add(digest(typed(child)))
        if child is not None:variants.setdefault(digest(child),{'count':0,'changes':{k:{'parent':parent[k],'child':child[k]} for k in changes},'request_ids':[]});variants[digest(child)]['count']+=1;variants[digest(child)]['request_ids'].append(r['request_id'])
    require(all(a[1]<=b[0] for a,b in zip(windows,windows[1:])),'serial request intervals overlap')
    for family,f in families.items():
        report=result['families'][family];require(dict(f['counts'])==report['dispositions'] and len(f['genomes'])==report['unique_eligible_genomes'],'family result arithmetic')
        passed=f['counts']['eligible']>=8 and len(f['genomes'])>=4 and (family!='typed' or len(f['execution'])>=4)
        require(passed==report['gate_passed'],'predeclared gate')
        families[family]={'attempts':sum(f['counts'].values()),'dispositions':dict(f['counts']),'unique_eligible_genomes':len(f['genomes']),'unique_typed_execution_signatures':len(f['execution']) if family=='typed' else None,'gate_passed':passed}
    meter=read(root/'telemetry_summary.json');samples=rows(root/'telemetry.jsonl');require(all(s['gpu_uuid']==meter['gpu_uuid'] for s in samples),'GPU telemetry identity')
    require(all(a['wall_seconds']<b['wall_seconds'] for a,b in zip(samples,samples[1:])),'telemetry ordering')
    require(meter['wall_start']<=windows[0][0] and windows[-1][1]<=meter['wall_end'],'telemetry covers all calls')
    energy=(samples[-1]['total_energy_mj']-samples[0]['total_energy_mj'])/1000;require(near(energy,result['gpu_energy_joules']) and near(meter['wall_end']-meter['wall_start'],result['allocated_gpu_seconds']),'GPU/energy total')
    require(tokens==[result['input_tokens_observed'],result['output_tokens_observed']] and near(allocation,result['summed_request_allocation_seconds']),'complete usage totals')
    report={'schema':1,'status':'closed_mutation_exploration_v4_independently_audited','confirmatory':False,'actual_new_model_requests':0,'directory':str(root),'analysis_sha256':sha(Path(__file__)),'manifest_sha256':sha(root/'manifest.json'),'result_sha256':sha(root/'result.json'),'source_digest':manifest['source_digest'],'configuration_sha256':sha(root/'configuration.json'),'families':families,'diversity_gate_passed':all(f['gate_passed'] for f in families.values()),'unique_compiled_canonical_outputs_including_parent':len(variants),'variants':variants,'raw_delta_fields_by_family':{family:dict(collections.Counter(json.loads(row['proposal']['raw'])['field'] for row in proposals if row['disposition']['family']==family)) for family in ('typed','text')},'model_requests':24,'input_tokens':tokens[0],'output_tokens':tokens[1],'allocated_gpu_seconds':result['allocated_gpu_seconds'],'summed_request_allocation_seconds':allocation,'gpu_energy_joules':energy,'limitations':['All24 charged proposals retained; gate remains failed and closed.','No runtime candidate was evaluated by this operator pilot; no usefulness claim.','Historical v3 ordinary TRAIN feedback remains attributed; no held-out/probe outcomes.','Allocated GPU wall intervals and board energy; not kernel-active time.']}
    with args.out.open('x') as stream:json.dump(report,stream,indent=2);stream.write('\n')
    print(json.dumps({k:report[k] for k in ('status','families','diversity_gate_passed','model_requests','input_tokens','output_tokens','allocated_gpu_seconds')},indent=2))
if __name__=='__main__':main()

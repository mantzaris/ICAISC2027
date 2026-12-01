#!/usr/bin/env python3
"""Independent audit of the closed24-call target-emitter-v5 pilot; never calls the model."""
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

def delta_field(raw):
    try:
        delta=json.loads(raw) if isinstance(raw,str) else raw
        return delta.get('field','invalid') if isinstance(delta,dict) else 'invalid'
    except (ValueError,TypeError):return 'invalid'

def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('duplicate JSON key')
        result[key]=value
    return result

def reconstruct(parent,raw,family,target,schema,count):
    delta=json.loads(raw,object_pairs_hook=unique_object) if isinstance(raw,str) else raw
    if not isinstance(delta,dict):raise ValueError('delta object required')
    field=delta.get('field');child=json.loads(canonical(parent))
    allowed={'typed':{'memory','triggers','message_priorities'},'text':{'delegation','replication','plan'}}[family]
    if field not in allowed:raise ValueError('wrong mutation family')
    if target is not None and (field!=target.partition(':')[0] or ':' in target and delta.get('store')!=target.partition(':')[2]):raise ValueError('wrong emitter target')
    if field=='memory':
        if set(delta)!={'field','store','order','limit'}:raise ValueError('memory fields')
        positions=[j for j,v in enumerate(child['memory']) if v['store']==delta['store']]
        if len(positions)!=1:raise ValueError('memory store')
        child['memory'][positions[0]]={k:delta[k] for k in ('store','order','limit')}
    else:
        if set(delta)!={'field','value'} or field not in ('triggers','message_priorities','delegation','replication','plan'):raise ValueError('replacement fields')
        if field in ('delegation','replication','plan') and (not isinstance(delta['value'],str) or len(delta['value'])>512):raise ValueError('text replacement bound')
        child[field]=delta['value']
    return schema.compile_runtime_genome(child,token_count=count)

def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args();root=args.run.resolve()
    result=read(root/'result.json');manifest=read(root/'manifest.json');config=read(root/'configuration.json');parent=read(root/'parent.json');feedback=read(root/'training_feedback.json')
    require(config['proposal_count']==24 and config['seed_start']==47000 and config['gate']=={'per_family_calls':12,'minimum_valid_nonidentity_per_family':8,'minimum_unique_valid_children_per_family':4,'minimum_unique_typed_execution_signatures':4},'unchanged prospective gates')
    require(result['status']=='completed_mutation_diversity_pilot' and result['error'] is None and not result['cleanup_errors'],'terminal pilot completion')
    for name,value in result['artifact_sha256'].items():require(sha(root/name)==value,'artifact '+name)
    require(config==manifest['configuration'] and digest(parent)==manifest['parent_sha256'],'configuration/parent binding')
    require(digest(manifest['source_sha256'])==result['source_digest']==manifest['source_digest'],'source digest')
    for name,value in manifest['source_sha256'].items():
        path=root/'source'/name.removeprefix('src/') if name.startswith('src/') else root/'configuration.json' if name.startswith('configs/') else root/Path(name).name
        require(sha(path)==value,'frozen source '+name)
    package='_mutation_target_v5_audit_frozen';source=root/'source/gprme';spec=importlib.util.spec_from_file_location(package,source/'__init__.py',submodule_search_locations=[str(source)]);mod=importlib.util.module_from_spec(spec);sys.modules[package]=mod;spec.loader.exec_module(mod)
    schema=importlib.import_module(package+'.schema');policy=importlib.import_module(package+'.mutation_policy');mutation=importlib.import_module(package+'.mutation');emitter=importlib.import_module(package+'.mutation_emitter')
    store=policy.TrainingFeedbackStore('private_plan_v4',historical_contracts=('private_plan_v3',));store.register(ROOT/config['feedback_candidate_directory'],ROOT/config['feedback_job_directory']);require(store.for_parent(parent)==feedback,'TRAIN feedback provenance')
    require(digest(feedback)==manifest['training_feedback_sha256'],'feedback digest')
    require(result['proposal_count']==result['http_dispatch_intents']==result['model_completion_envelopes']==24,'terminal fixed-count counters')
    journal=mutation.audit_mutation_journal(root/'mutation_journal');require(journal['status']=='settled' and journal==result['journal_audit'],'WAL audit')
    terminal=rows(root/'mutation_journal/terminal.jsonl');life=rows(root/'mutation_journal/lifecycle.jsonl');proposals=rows(root/'proposals.jsonl')
    require(len(terminal)==len(proposals)==24 and [r['index'] for r in proposals]==list(range(24)),'fixed complete schedule')
    dispatch={r['attempt_id']:r for r in life if r['event']=='dispatch_intent'};settled={r['attempt_id']:r for r in life if r['event']=='terminal'};submitted={r['attempt_id']:r for r in life if r['event']=='submitted'}
    require(len(life)==72 and len(dispatch)==len(settled)==len(submitted)==24,'one submitted/dispatch/terminal per attempt')
    operator=read(root/'operator_snapshot_contract.json')
    require(operator['sampling']=={'temperature':1.0,'top_p':1.0,'top_k':-1} and operator['operator_revision']=='training_feedback_target_v5','operator snapshot sampling')
    require(read(root/'mutation_journal/manifest.json')['operator_snapshot_contract']==operator,'journal operator snapshot')
    installation=read(root/'installation.json')
    require(operator['installation_manifest_sha256']==sha(root/'installation.json'),'installation snapshot identity')
    require(all(operator[k]==config[k]==installation[k] for k in ('model','model_revision','tokenizer_revision')),'model/tokenizer identity')
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained(installation['model_path'],local_files_only=True,revision=config['tokenizer_revision'])
    count=lambda value:len(tokenizer.encode(value,add_special_tokens=False))
    variants={};families={f:{'counts':collections.Counter(),'genomes':set(),'execution':set()} for f in ('typed','text')};tokens=[0,0];allocation=0;windows=[]
    for i,(r,proposal) in enumerate(zip(terminal,proposals)):
        aid=r['attempt_id'];require(submitted[aid]['proposal_index']==i and submitted[aid]['request_id']==r['request_id']==proposal['proposal']['request_id'],'proposal index/request identity');family=('typed','text')[i%2];target=emitter.target_for(i,config['target_emitter']['seed'])
        require(proposal['emitter_target']==target==config['emitter_targets'][i],'target schedule')
        capped=r['finish_reason']!='stop' or r['prompt_tokens']>3072 or r['completion_tokens']>1024
        expected_raw={'invalid_mutation':'truncated or token-budget violation','request_id':r['request_id']} if capped else r['raw_completion']
        try:child=reconstruct(parent,expected_raw,family,target,schema,count)
        except (ValueError,TypeError,KeyError):
            child=None;changes=[];status='invalid_delta'
            require(proposal['disposition']['status']==r['proposal_disposition']['status']==status and proposal['disposition']['family']==r['proposal_disposition']['family']==family,'invalid output retained')
            require(isinstance(proposal['disposition'].get('error'),str),'invalid-output diagnostic missing')
            independent=proposal['disposition']
            require('compiled_genome' not in r,'invalid delta acquired compiled child')
        else:
            require(child==r['compiled_genome'] and digest(child)==r['compiled_genome_sha256'],'independent trusted edit application')
            changes=sorted(k for k in parent if parent[k]!=child[k]);allowed={'typed':{'triggers','memory','message_priorities'},'text':{'delegation','replication','plan'}}[family]
            status='identity_proposal' if not changes else 'wrong_mutation_family' if not set(changes)<=allowed else 'no_executable_typed_edit' if family=='typed' and typed(parent)==typed(child) else 'eligible'
            independent={'status':status,'family':family,'changed_fields':changes,'parent_sha256':digest(parent),'child_sha256':digest(child),'executable_typed_sha256':digest(typed(child)) if family=='typed' and status=='eligible' else None}
        require(proposal['disposition']==independent==r['proposal_disposition'],'independent mutation disposition')
        expected_contract={'revision':'training_feedback_target_v5','runtime_contract_revision':'private_plan_v4','family':family,'parent_sha256':digest(parent),'feedback_sha256':digest(feedback),'operator_snapshot_sha256':digest(operator),'sampling':operator['sampling'],'target_emitter':config['target_emitter'],'emitter_target':target,'prompt_feedback_sha256':digest({k:feedback[k] for k in ('schema','suite','parent_sha256','target_contract_revision','status','records')})}
        require(r['operator_snapshot_contract']==operator and r['mutation_contract']==expected_contract,'complete per-attempt mutation contract')
        require(proposal['proposal']['metadata']==r and proposal['proposal']['raw']==expected_raw,'proposal/immutable terminal join')
        require(settled[aid]['record']==r and settled[aid]['record_sha256']==digest(r),'terminal seal')
        require(dispatch[aid]['request_body']==r['request_body'] and hashlib.sha256(r['request_body'].encode()).hexdigest()==r['request_body_sha256']==dispatch[aid]['request_body_sha256'],'dispatch body')
        body=json.loads(r['request_body']);user=json.loads(body['messages'][1]['content']);require(body==r['request'] and body['seed']==47000+i and body['temperature']==1.0 and body['top_p']==1.0 and body['top_k']==-1,'request seed/body')
        require(user['parent']==parent and user['proposal_index']==i and user['family']==family and user['ordinary_feedback_sha256']==digest({k:feedback[k] for k in ('schema','suite','parent_sha256','target_contract_revision','status','records')}),'submitted parent/family/feedback')
        require('feedback_sha256' not in user and body['messages']==emitter.target_messages(parent,i,feedback,'private_plan_v4',config['target_emitter']['seed']),'ordinary-only exact model-facing prompt')
        require(body['response_format']=={'type':'json_schema','json_schema':{'name':'genome_delta','schema':emitter.target_schema(i,config['target_emitter']['seed'])}},'complete assigned-target response format')
        require(set(body)=={'model','messages','max_tokens','temperature','top_p','top_k','seed','chat_template_kwargs','response_format'} and body['model']==config['model'] and body['max_tokens']==1024 and body['chat_template_kwargs']=={'enable_thinking':False},'exact production body constants')
        require(dispatch[aid]['training_feedback']==r['training_feedback']==feedback and submitted[aid]['parent_hash']==digest(parent),'dispatch feedback and parent')
        require(r['server_request'] and r['status']=='completed','actual completed response including retained truncation')
        require(len(r['response']['choices'])==1 and r['response']['choices'][0]['message']['content']==r['raw_completion'] and r['response']['choices'][0]['finish_reason']==r['finish_reason'],'raw response/finish reason changed')
        for k,key in enumerate(('prompt_tokens','completion_tokens')):
            require(r[key]==r['response']['usage'][key] and type(r[key]) is int and r[key]>=0,'observed complete usage');tokens[k]+=r[key]
        near=lambda a,b:math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-7)
        require(all(type(r[k]) in (int,float) and math.isfinite(r[k]) for k in ('start_wall','end_wall','wall_seconds')) and r['end_wall']>=r['start_wall'] and near(r['wall_seconds'],r['end_wall']-r['start_wall']),'finite request interval')
        require(near(r['accounting']['gpu_seconds'],r['end_wall']-r['start_wall']) and near(proposal['proposal']['gpu_seconds'],r['accounting']['gpu_seconds']),'request allocation');allocation+=r['accounting']['gpu_seconds'];windows.append((r['start_wall'],r['end_wall']))
        families[family]['counts'][status]+=1
        if status=='eligible':families[family]['genomes'].add(digest(child));families[family]['execution'].add(digest(typed(child)))
        if child is not None:variants.setdefault(digest(child),{'count':0,'changes':{k:{'parent':parent[k],'child':child[k]} for k in changes},'request_ids':[]});variants[digest(child)]['count']+=1;variants[digest(child)]['request_ids'].append(r['request_id'])
    require(all(a[1]<=b[0] for a,b in zip(windows,windows[1:])),'serial request intervals overlap')
    for family,f in families.items():
        report=result['families'][family];require(report['attempts']==sum(f['counts'].values())==12 and report['eligible_nonidentity']==f['counts']['eligible'] and dict(f['counts'])==report['dispositions'] and len(f['genomes'])==report['unique_eligible_genomes'] and sorted(f['genomes'])==report['genome_sha256'],'family result arithmetic')
        passed=f['counts']['eligible']>=8 and len(f['genomes'])>=4 and (family!='typed' or len(f['execution'])>=4)
        require(passed==report['gate_passed'],'predeclared gate')
        families[family]={'attempts':sum(f['counts'].values()),'dispositions':dict(f['counts']),'unique_eligible_genomes':len(f['genomes']),'unique_typed_execution_signatures':len(f['execution']) if family=='typed' else None,'gate_passed':passed}
    meter=read(root/'telemetry_summary.json');samples=rows(root/'telemetry.jsonl');require(all(s['gpu_uuid']==meter['gpu_uuid']==installation['gpu_uuid'] for s in samples),'GPU telemetry identity')
    require(all(a['wall_seconds']<b['wall_seconds'] for a,b in zip(samples,samples[1:])),'telemetry ordering')
    require(meter['energy_method']=='nvml_counter_delta' and meter['measurement_origins']==['nvml'] and not meter['counter_reset_detected'] and meter['measurement_error_samples']==meter['callback_error_samples']==0,'measured supported energy method')
    require(len(samples)==meter['samples']==meter['counter_samples'] and all(type(s.get('total_energy_mj')) in (int,float) and math.isfinite(s['total_energy_mj']) and s['total_energy_mj']>=0 for s in samples),'complete finite measured energy counters')
    require(all(a['total_energy_mj']<=b['total_energy_mj'] for a,b in zip(samples,samples[1:])),'energy counter reset')
    require(max(s['memory_used_bytes'] for s in samples)==meter['peak_vram_bytes'] and meter['energy_wall_interval']==[samples[0]['wall_seconds'],samples[-1]['wall_seconds']],'telemetry peak/counter interval')
    require(meter['wall_start']<=windows[0][0] and windows[-1][1]<=meter['wall_end'],'telemetry covers all calls')
    energy=(samples[-1]['total_energy_mj']-samples[0]['total_energy_mj'])/1000;require(near(energy,result['gpu_energy_joules']) and near(energy,meter['gpu_energy_joules']) and near(energy,meter['counter_energy_joules']) and near(meter['wall_end']-meter['wall_start'],result['allocated_gpu_seconds']),'GPU/energy total')
    require(tokens==[result['input_tokens_observed'],result['output_tokens_observed']] and near(allocation,result['summed_request_allocation_seconds']),'complete usage totals')
    report={'schema':1,'status':'closed_mutation_target_v5_independently_audited','confirmatory':False,'actual_new_model_requests':0,'directory':str(root),'analysis_sha256':sha(Path(__file__)),'manifest_sha256':sha(root/'manifest.json'),'result_sha256':sha(root/'result.json'),'source_digest':manifest['source_digest'],'configuration_sha256':sha(root/'configuration.json'),'families':families,'diversity_gate_passed':all(f['gate_passed'] for f in families.values()),'unique_compiled_canonical_outputs_including_parent':len(variants),'variants':variants,'raw_delta_fields_by_family':{family:dict(collections.Counter(delta_field(row['proposal']['raw']) for row in proposals if row['disposition']['family']==family)) for family in ('typed','text')},'model_requests':24,'input_tokens':tokens[0],'output_tokens':tokens[1],'allocated_gpu_seconds':result['allocated_gpu_seconds'],'summed_request_allocation_seconds':allocation,'gpu_energy_joules':energy,'limitations':['All24 charged proposals retained; fixed gate evaluated without optional retries.','No runtime candidate was evaluated by this operator pilot; no usefulness claim. Target coverage is emitter-controlled; the model chooses replacements.','Historical v3 ordinary TRAIN feedback remains attributed; no held-out/probe outcomes.','Allocated GPU wall intervals and board energy; not kernel-active time.']}
    coverage={}
    for target in config['target_emitter']['targets']:
        subset=[r for r in proposals if r['emitter_target']==target];eligible=[r for r in subset if r['disposition']['status']=='eligible']
        coverage[target]={'emitter_assigned_attempts':len(subset),'eligible_nonidentity':len(eligible),'unique_eligible_replacements':len({digest(json.loads(r['proposal']['raw'])) for r in eligible}),'raw_serializations':len({digest(r['proposal']['raw']) for r in eligible}),'unique_eligible_children':len({r['disposition']['child_sha256'] for r in eligible})}
    require(coverage==result['emitter_controlled_target_coverage'],'independent per-target coverage arithmetic')
    require(report['diversity_gate_passed']==result['diversity_gate_passed'],'overall diversity gate')
    report['emitter_controlled_target_coverage']=coverage
    report['eligible_proposal_indices']=[r['index'] for r in proposals if r['disposition']['status']=='eligible']
    report['eligible_sequence_rule']='Every eligible proposal in original index order; duplicates remain separate charged proposal observations, not independent genomes.'
    with args.out.open('x') as stream:json.dump(report,stream,indent=2);stream.write('\n')
    print(json.dumps({k:report[k] for k in ('status','families','diversity_gate_passed','model_requests','input_tokens','output_tokens','allocated_gpu_seconds')},indent=2))
if __name__=='__main__':main()

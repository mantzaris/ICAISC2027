#!/usr/bin/env python3
"""Production-body interception and CPU grammar checks; zero HTTP/model calls."""
import argparse,copy,hashlib,io,json,random,sys,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from gprme.mutation import ModelMutation
from gprme.mutation_delta import apply_delta,delta_messages,delta_schema
from gprme.mutation_policy import EXPLORATION_REVISION as REVISION
from gprme.mutation_policy import TrainingFeedbackStore,digest
from gprme.schema import DEFAULT_GENOME,compile_runtime_genome,canonical

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    config=json.loads((ROOT/'configs/mutation_exploration_v4_development.json').read_text());model=json.loads((ROOT/'data/manifests/local_model.json').read_text())
    from transformers import AutoTokenizer
    import xgrammar as xgr
    from vllm.v1.structured_output.backend_xgrammar import has_xgrammar_unsupported_json_features
    tokenizer=AutoTokenizer.from_pretrained(model['local_path'],local_files_only=True,revision=config['tokenizer_revision']);count=lambda s:len(tokenizer.encode(s,add_special_tokens=False))
    parent=json.loads((ROOT/config['parent_file']).read_text());store=TrainingFeedbackStore('private_plan_v4',historical_contracts=('private_plan_v3',));store.register(ROOT/config['feedback_candidate_directory'],ROOT/config['feedback_job_directory']);feedback=store.for_parent(parent)
    info=xgr.TokenizerInfo.from_huggingface(tokenizer,vocab_size=151936);compiler=xgr.GrammarCompiler(info,max_threads=1);cases=[];bodies=[];synthetic=[]
    deltas=[{'field':'memory','store':'observations','order':'source_diverse','limit':8},{'field':'plan','value':'Choose a useful plan using received task deadlines and held evidence.'}]
    with tempfile.TemporaryDirectory(prefix='delta-cpu-',dir=ROOT/'work') as folder:
        adapter=ModelMutation('http://127.0.0.1:8000',config['model'],config['model_revision'],tokenizer,config['tokenizer_revision'],lambda r:{'gpu_seconds':0,'allocation_basis':'explicit CPU preflight fixture, zero HTTP/model work'},run_id='cpu-preflight',journal_dir=Path(folder)/'journal',seed=config['seed_start'],operator_revision=REVISION,feedback_provider=store,runtime_contract_revision='private_plan_v4')
        def intercept(request,**kwargs):
            body=request.data.decode();value=json.loads(body);index=len(bodies);bodies.append(body)
            if {k:value[k] for k in ('temperature','top_p','top_k')}!={k:config[k] for k in ('temperature','top_p','top_k')}:raise AssertionError('exact sampling')
            wire=json.dumps(deltas[index]);n=len(tokenizer.apply_chat_template(value['messages'],tokenize=True,add_generation_prompt=True,enable_thinking=False))
            return io.BytesIO(json.dumps({'choices':[{'finish_reason':'stop','message':{'content':wire}}],'usage':{'prompt_tokens':n,'completion_tokens':count(wire)}}).encode())
        try:
            with patch('gprme.mutation.urlopen',side_effect=intercept):
                for i in range(2):synthetic.append(adapter(parent,i,random.Random(i)))
        finally:adapter.close()
    for index,family in enumerate(('typed','text')):
        body=json.loads(bodies[index]);schema=body['response_format']['json_schema']['schema']
        if schema!=delta_schema(family) or has_xgrammar_unsupported_json_features(schema):raise AssertionError('production schema/installed support')
        compiled=compiler.compile_json_schema(json.dumps(schema),any_whitespace=False)
        accepts=lambda value:xgr.GrammarMatcher(compiled).accept_string(json.dumps(value))
        if not accepts(deltas[index]):raise AssertionError('valid edit outside installed grammar')
        accepted_child=apply_delta(synthetic[index]['raw'],parent,family,count)
        if accepted_child!=synthetic[index]['metadata']['compiled_genome']:raise AssertionError('production delta application changed')
        checks=[]
        if family=='typed':
            for store_name in ('observations','tasks','assertions'):
                for limit in range(-2,31):
                    value={'field':'memory','store':store_name,'order':'recent' if store_name!='tasks' else 'deadline','limit':limit}
                    expected=0<=limit<=(8 if store_name=='assertions' else 24)
                    try:apply_delta(value,parent,family,count);admission=True
                    except ValueError:admission=False
                    grammar=accepts(value)
                    if admission!=expected or (expected and not grammar):raise AssertionError(('integer domain',store_name,limit,admission,grammar))
                    if grammar!=admission:checks.append({'case':'integer_bound','store':store_name,'value':limit,'grammar_accepts':grammar,'independent_admission':admission})
            invalid=[{'field':'roles','value':['bad']},{'field':'memory','store':'foreign','order':'recent','limit':8},{'field':'triggers','value':['new_tool']}]
        else:invalid=[{'field':'plan','value':'x'*513},{'field':'memory','value':'no'},{'field':'plan','value':'x','extra':'no'}]
        for value in invalid:
            try:apply_delta(value,parent,family,count)
            except ValueError:pass
            else:raise AssertionError('invalid edit admitted')
            checks.append({'case':'invalid_edit','delta':value if len(str(value))<150 else {'field':value['field'],'value_length':len(value['value'])},'grammar_accepts':accepts(value),'independent_admission':False})
        cases.append({'family':family,'production_body_sha256':hashlib.sha256(bodies[index].encode()).hexdigest(),'prompt_tokens':synthetic[index]['metadata']['prompt_tokens'],'valid_edit_accepted':True,'grammar_vs_admission_checks':checks})
    large=copy.deepcopy(DEFAULT_GENOME)
    while True:
        candidate=copy.deepcopy(large);key=min(('delegation','replication','plan'),key=lambda k:len(candidate[k]));candidate[key]+=' Qxz.'
        try:compile_runtime_genome(candidate,count)
        except ValueError:break
        large=candidate
    f=copy.deepcopy(feedback);f['parent_sha256']=digest(large)
    for row in f['records']:
        row['world']='Qxz.'*32
        for key,value in row.items():
            if type(value) is int:row[key]=10**9
        row['rejection_counts']={k:10**9 for k in row['rejection_counts']}
    maximum=[]
    for i in range(2):
        n=len(tokenizer.apply_chat_template(delta_messages(large,i,f,'private_plan_v4'),tokenize=True,add_generation_prompt=True,enable_thinking=False))
        if n>3072:raise AssertionError('near-limit prompt overflow')
        maximum.append({'family':('typed','text')[i],'genome_tokens':count(canonical(large)),'prompt_tokens':n})
    old_root=ROOT/'work/mutation_delta_v3/20261201T120643730724Z'
    old_rows=[json.loads(line) for line in (old_root/'proposals.jsonl').read_text().splitlines()]
    old_schema=json.loads(old_rows[0]['proposal']['metadata']['request_body'])['response_format']['json_schema']['schema']
    if old_schema!=delta_schema('typed'):raise AssertionError('delta schema changed')
    old_grammar=compiler.compile_json_schema(json.dumps(old_schema),any_whitespace=False)
    alternatives=[]
    for delta in ({'field':'memory','store':'observations','order':'source_diverse','limit':8},
                  {'field':'message_priorities','value':['task','corroboration','fresh_evidence']}):
        wire=json.dumps(delta);string_ok=xgr.GrammarMatcher(old_grammar).accept_string(wire);matcher=xgr.GrammarMatcher(old_grammar)
        tokens_ok=all(matcher.accept_token(token) for token in tokenizer.encode(wire,add_special_tokens=False))
        if not string_ok or not tokens_ok:raise AssertionError('retained v3 grammar forbids alternative field')
        alternatives.append({'delta':delta,'whole_string_accepted':string_ok,'all_token_ids_accepted':tokens_ok})
    body_differences=[]
    for i in range(2):
        new=json.loads(bodies[i]);old=json.loads(old_rows[i]['proposal']['metadata']['request_body'])
        changed=sorted(k for k in set(new)|set(old) if new.get(k)!=old.get(k))
        if changed!=['seed','temperature','top_k','top_p']:raise AssertionError(('more than approved sampling changed',changed))
        body_differences.append({'family':('typed','text')[i],'changed_fields_vs_v3':changed})
    if sha(ROOT/'src/gprme/mutation_delta.py')!=sha(old_root/'source/gprme/mutation_delta.py'):raise AssertionError('delta source changed')
    result={'schema':1,'status':'mutation_exploration_v4_cpu_preflight_passed','actual_model_requests':0,'actual_http_requests':0,'synthetic_production_interceptions':2,'operator_revision':REVISION,'cases':cases,'near_maximum_genome':maximum,'operator_snapshot_contract':adapter.snapshot_contract(),'retained_v3_schema_alternative_checks':alternatives,'http_differences_vs_v3':body_differences,'feedback_sha256':digest(feedback),'tokenizer_revision':config['tokenizer_revision'],
        'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'src/gprme/mutation.py',ROOT/'src/gprme/mutation_policy.py',ROOT/'src/gprme/mutation_delta.py',ROOT/'src/gprme/search.py',ROOT/'src/gprme/schema.py',ROOT/'configs/mutation_exploration_v4_development.json',Path(__file__)]},
        'limitations':['Zero model requests; synthetic interceptor responses do not establish mutation diversity.','Generation omits string length/uniqueness masks; numeric bounds are independently checked and grammar mismatches above are explicit.','Trusted application replaces only the model-declared field/clause; actual output remains raw and is not repaired.']}
    with args.out.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()

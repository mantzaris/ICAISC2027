#!/usr/bin/env python3
"""Exact production-body CPU checks; synthetic outputs and zero HTTP/model calls."""
import argparse,copy,hashlib,io,json,random,sys,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'tests'))
from gprme.mutation import ModelMutation
from gprme.mutation_emitter import REVISION,emitter_contract,target_for,target_schema,target_messages,apply_target_delta
from gprme.mutation_policy import TrainingFeedbackStore,digest
from gprme.schema import DEFAULT_GENOME,compile_runtime_genome,canonical
from test_mutation_emitter import delta_for

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--raw-out',type=Path,required=True);args=parser.parse_args()
    cfg=json.loads((ROOT/'configs/mutation_target_v5_development.json').read_text());model=json.loads((ROOT/'data/manifests/local_model.json').read_text());seed=cfg['target_emitter']['seed']
    assert cfg['target_emitter']==emitter_contract(seed) and cfg['emitter_targets']==[target_for(i,seed) for i in range(24)]
    from transformers import AutoTokenizer
    import xgrammar as xgr
    from vllm.v1.structured_output.backend_xgrammar import has_xgrammar_unsupported_json_features
    tokenizer=AutoTokenizer.from_pretrained(model['local_path'],local_files_only=True,revision=cfg['tokenizer_revision']);count=lambda s:len(tokenizer.encode(s,add_special_tokens=False))
    compiler=xgr.GrammarCompiler(xgr.TokenizerInfo.from_huggingface(tokenizer,vocab_size=151936),max_threads=1)
    parent=json.loads((ROOT/cfg['parent_file']).read_text());store=TrainingFeedbackStore('private_plan_v4',historical_contracts=('private_plan_v3',));store.register(ROOT/cfg['feedback_candidate_directory'],ROOT/cfg['feedback_job_directory']);feedback=store.for_parent(parent)
    indices=[0,2,4,6,8,1];cases=[];raw_records=[]
    with tempfile.TemporaryDirectory(prefix='target-preflight-',dir=ROOT/'work') as folder:
        adapter=ModelMutation('http://127.0.0.1:8000',cfg['model'],cfg['model_revision'],tokenizer,cfg['tokenizer_revision'],lambda r:{'gpu_seconds':0,'allocation_basis':'explicit synthetic CPU preflight'},run_id='cpu-target',journal_dir=Path(folder)/'journal',seed=cfg['seed_start'],operator_revision=REVISION,feedback_provider=store,runtime_contract_revision='private_plan_v4',emitter_seed=seed)
        try:
            for index in indices:
                target=target_for(index,seed);delta=delta_for(target,parent) if target else {'field':'plan','value':'Choose useful actions from received tasks and held evidence.'};bodies=[]
                def intercept(request,**kwargs):
                    bodies.append(request.data.decode());body=json.loads(bodies[-1]);wire=json.dumps(delta)
                    return io.BytesIO(json.dumps({'choices':[{'finish_reason':'stop','message':{'content':wire}}],'usage':{'prompt_tokens':len(tokenizer.apply_chat_template(body['messages'],tokenize=True,add_generation_prompt=True,enable_thinking=False)),'completion_tokens':count(wire)}}).encode())
                with patch('gprme.mutation.urlopen',side_effect=intercept):proposal=adapter(parent,index,random.Random(index))
                record=proposal['metadata'];raw_records.append(record);schema=json.loads(bodies[0])['response_format']['json_schema']['schema']
                assert schema==target_schema(index,seed) and not has_xgrammar_unsupported_json_features(schema)
                compiled=compiler.compile_json_schema(json.dumps(schema),any_whitespace=False)
                def accepted(value):
                    wire=json.dumps(value);whole=xgr.GrammarMatcher(compiled).accept_string(wire);matcher=xgr.GrammarMatcher(compiled)
                    tokens=all(matcher.accept_token(token) for token in tokenizer.encode(wire,add_special_tokens=False));return whole,tokens
                assert accepted(delta)==(True,True)
                assert apply_target_delta(proposal['raw'],parent,index,seed,count)==record['compiled_genome']
                checks=[]
                if target:
                    identity=delta_for(target,parent,True);assert accepted(identity)==(True,True) and apply_target_delta(identity,parent,index,seed,count)==parent
                    for other in cfg['target_emitter']['targets']:
                        if other==target:continue
                        wrong=delta_for(other,parent);assert accepted(wrong)==(False,False)
                        try:apply_target_delta(wrong,parent,index,seed,count)
                        except ValueError:pass
                        else:raise AssertionError('wrong target admitted')
                    if target.startswith('memory:'):
                        for limit in range(-2,31):
                            value=dict(identity,limit=limit);expected=0<=limit<=(8 if value['store']=='assertions' else 24)
                            try:apply_target_delta(value,parent,index,seed,count);admit=True
                            except ValueError:admit=False
                            assert admit==expected
                            grammar=accepted(value)[0]
                            if expected:assert grammar
                            if grammar!=admit:checks.append({'limit':limit,'grammar_accepts':grammar,'independent_admission':admit})
                cases.append({'proposal_index':index,'emitter_target':target,'prompt_tokens':record['prompt_tokens'],'request_body_sha256':record['request_body_sha256'],'synthetic_valid_edit_string_and_tokens_accepted':True,'numeric_grammar_admission_differences':checks})
        finally:adapter.close()
    large=copy.deepcopy(DEFAULT_GENOME)
    while True:
        candidate=copy.deepcopy(large);key=min(('delegation','replication','plan'),key=lambda k:len(candidate[k]));candidate[key]+=' Qxz.'
        try:compile_runtime_genome(candidate,count)
        except ValueError:break
        large=candidate
    bounded=copy.deepcopy(feedback);bounded['parent_sha256']=digest(large)
    for row in bounded['records']:
        row['world']='Qxz.'*32
        for key,value in row.items():
            if type(value) is int:row[key]=10**9
        row['rejection_counts']={k:10**9 for k in row['rejection_counts']};row['policy_error_requests']=10**9
    maximum=[]
    for index in indices:
        tokens=len(tokenizer.apply_chat_template(target_messages(large,index,bounded,'private_plan_v4',seed),tokenize=True,add_generation_prompt=True,enable_thinking=False));assert tokens<=3072
        maximum.append({'emitter_target':target_for(index,seed),'genome_tokens':count(canonical(large)),'prompt_tokens':tokens})
    with args.raw_out.open('x') as stream:json.dump({'synthetic_records':raw_records},stream,indent=2)
    files=['src/gprme/mutation.py','src/gprme/mutation_policy.py','src/gprme/mutation_delta.py','src/gprme/mutation_emitter.py','src/gprme/record_io.py','src/gprme/compressed_evidence.py','src/gprme/evidence.py','src/gprme/search.py','src/gprme/schema.py','configs/mutation_target_v5_development.json','scripts/run_mutation_target.py','tests/test_mutation_emitter.py',str(Path(__file__).relative_to(ROOT))]
    result={'schema':1,'status':'mutation_target_v5_cpu_preflight_passed','actual_model_requests':0,'actual_http_requests':0,'synthetic_production_interceptions':6,'operator_revision':REVISION,'operator_snapshot_contract':adapter.snapshot_contract(),'cases':cases,'near_maximum_genome':maximum,'feedback_sha256':digest(feedback),'tokenizer_revision':cfg['tokenizer_revision'],'source_sha256':{name:sha(ROOT/name) for name in files},'synthetic_records':{'path':str(args.raw_out.resolve()),'sha256':sha(args.raw_out)},'limitations':['Synthetic CPU fixtures establish executable scope and format, not model diversity.','Typed target coverage is emitter-controlled; all replacement values remain model-selected. Parent identity values remain admissible.','Numeric/length/uniqueness decoder limitations do not weaken independent compiler checks.']}
    with args.out.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps({'status':result['status'],'cases':cases,'near_maximum_genome':maximum,'actual_model_requests':0},indent=2))
if __name__=='__main__':main()

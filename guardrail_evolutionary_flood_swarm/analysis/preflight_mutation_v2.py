#!/usr/bin/env python3
"""Pinned-tokenizer mutation prompt preflight; no backend or HTTP is created."""
import argparse,copy,json,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from gprme.mutation_policy import TrainingFeedbackStore,mutation_messages,digest,REVISION
from gprme.schema import DEFAULT_GENOME,canonical,compile_runtime_genome,GENOME_SCHEMA,generation_schema

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    config=json.loads((ROOT/'configs/mutation_diversity_v2_development.json').read_text());model=json.loads((ROOT/'data/manifests/local_model.json').read_text())
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained(model['local_path'],local_files_only=True,revision=config['tokenizer_revision'])
    count=lambda text:len(tokenizer.encode(text,add_special_tokens=False))
    parent=json.loads((ROOT/config['parent_file']).read_text());store=TrainingFeedbackStore(config['runtime_contract_revision'],historical_contracts=config['allowed_historical_contracts']);store.register(ROOT/config['feedback_candidate_directory'],ROOT/config['feedback_job_directory']);feedback=store.for_parent(parent)
    large=copy.deepcopy(DEFAULT_GENOME)
    while True:
        candidate=copy.deepcopy(large);key=min(('delegation','replication','plan'),key=lambda k:len(candidate[k]));candidate[key]+=' Qxz.'
        try:compile_runtime_genome(candidate,count)
        except ValueError:break
        large=candidate
    cases=[]
    for label,g in [('registered_parent',parent),('near_maximum_genome',large)]:
        f=copy.deepcopy(feedback);f['parent_sha256']=digest(g)
        if label!='registered_parent':
            for row in f['records']:
                row['world']='Qxz.'*32
                for key,value in row.items():
                    if type(value) is int:row[key]=10**9
                row['rejection_counts']={k:10**9 for k in row['rejection_counts']}
        for index in (0,1):
            messages=mutation_messages(g,index,f,config['runtime_contract_revision']);n=len(tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,enable_thinking=False))
            if n>3072:raise AssertionError((label,index,n))
            cases.append({'case':label,'family':('typed','text')[index],'genome_tokens':count(canonical(g)),'prompt_tokens':n,'feedback_sha256':digest(f),'messages_sha256':digest(messages)})
    # Installed decoder compatibility is verified without GPU inference. Numeric
    # limits and uniqueness remain enforced by the independent compiler.
    import xgrammar as xgr
    from vllm.v1.structured_output.backend_xgrammar import has_xgrammar_unsupported_json_features
    schema=generation_schema(GENOME_SCHEMA)
    if has_xgrammar_unsupported_json_features(schema):raise AssertionError('unsupported xgrammar schema')
    info=xgr.TokenizerInfo.from_huggingface(tokenizer,vocab_size=151936)
    compiled=xgr.GrammarCompiler(info,max_threads=1).compile_json_schema(json.dumps(schema),any_whitespace=False)
    wire={key:parent[key] for key in schema['properties']}
    wire['memory']=[{key:row[key] for key in ('store','order','limit')} for row in parent['memory']]
    wire_text=json.dumps(wire)
    if json.loads(wire_text)!=parent:raise AssertionError('synthetic serialization changed parent')
    accepted=xgr.GrammarMatcher(compiled).accept_string(wire_text)
    if not accepted:raise AssertionError('registered parent outside generation grammar')
    result={'schema':1,'status':'mutation_v2_cpu_preflight_passed','actual_model_requests':0,'actual_http_requests':0,'operator_revision':REVISION,'cases':cases,
        'grammar_registered_parent_accepted':accepted,'feedback_sha256':digest(feedback),'tokenizer_revision':config['tokenizer_revision'],
        'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'src/gprme/mutation.py',ROOT/'src/gprme/mutation_policy.py',ROOT/'src/gprme/search.py',ROOT/'src/gprme/schema.py',ROOT/'configs/mutation_diversity_v2_development.json',Path(__file__)]},
        'limitation':'Synthetic near-limit genome and bounded feedback probe; every actual dispatch independently checks exact3072-token prompt cap, without truncation. This is not model diversity or efficacy evidence.'}
    with args.out.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Exact emitted-body v4 language/token test; zero HTTP/model requests."""
import argparse,copy,gzip,hashlib,io,json,string,time
from pathlib import Path
from unittest.mock import patch
from gprme.serving import VLLMBackend
from gprme.schema import (DEFAULT_GENOME,VALIDITY_SECONDS,compile_runtime_genome,
    compile_plan_v4_for_context,InvalidPlan,canonical)
from gprme.prompting import RuntimePromptCounter
from gprme.runtime_policy import RuntimePolicy
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def single_edits(labels):
    values={'','0','30','60','90','SHORT','None','短','short\n','short\x00'}
    alphabet=string.ascii_letters+string.digits+string.punctuation+' '
    for label in labels:
        values.update(label[:i] for i in range(len(label)))
        values.update(label[i:] for i in range(1,len(label)))
        for i in range(len(label)):
            values.add(label[:i]+label[i+1:])
            values.update(label[:i]+ch+label[i+1:] for ch in alphabet)
        for i in range(len(label)+1):values.update(label[:i]+ch+label[i:] for ch in alphabet)
        values.update(label+other for other in labels)
    return sorted(values|set(labels))
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    if args.out.exists():raise FileExistsError('preserve prior preflights')
    import xgrammar as xgr
    model=json.loads((ROOT/'data/manifests/local_model.json').read_text());genome=json.loads((ROOT/'configs/pilot_genome.json').read_text())
    source=ROOT/'work/private_plan_v3/qualification-seed100-attempt0';manifest=json.loads((source/'manifest.json').read_text())
    if sha(source/'model_raw.jsonl.gz')!=manifest['artifact_sha256']['model_raw.jsonl.gz']:raise ValueError('source hash mismatch')
    rows=[json.loads(line) for line in gzip.open(source/'model_raw.jsonl.gz','rt')]
    contexts=[copy.deepcopy(next(r['context'] for r in rows if not r['context']['tasks'])),copy.deepcopy(next(r['context'] for r in rows if r['context']['tasks']))]
    backend=VLLMBackend('http://127.0.0.1:8000',model['model'],model['model_revision'],model['local_path'],model['tokenizer_revision'],genome=genome)
    vocab=json.loads((Path(model['local_path'])/'config.json').read_text())['vocab_size'];compiler=xgr.GrammarCompiler(xgr.TokenizerInfo.from_huggingface(backend.tokenizer,vocab_size=vocab),max_threads=1)
    def accepted(grammar,text):
        matcher=xgr.GrammarMatcher(grammar,terminate_without_stop_token=True)
        for token in backend.tokenizer.encode(text,add_special_tokens=False):
            if not matcher.accept_token(token):return False
        return matcher.is_terminated()
    cases=[]
    try:
        for index,context in enumerate(contexts):
            value={'validity':'medium','requires':[],'steps':[{'op':'wait','args':[]}],'fallback':'wait'}
            if context['tasks']:
                task=context['tasks'][0];value['steps']=[{'op':'move','args':[str(task['x']),str(task['y'])]},{'op':'sample','args':[]},{'op':'transmit','args':[task['gateway'],'$sample']}]
            captured={}
            def intercept(request,**kwargs):
                captured['body']=request.data.decode();payload=json.loads(captured['body'])
                count=len(backend.tokenizer.apply_chat_template(payload['messages'],tokenize=True,add_generation_prompt=True,enable_thinking=False))
                return io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps(value)},'finish_reason':'stop'}],'usage':{'prompt_tokens':count,'completion_tokens':len(backend.tokenizer.encode(json.dumps(value)))}}).encode())
            with patch('gprme.serving.urlopen',side_effect=intercept):backend._generate(context,'r-'+str(index+1),time.monotonic())
            body=captured['body'];schema=json.loads(body)['response_format']['json_schema']['schema']
            grammar=compiler.compile_json_schema(schema,any_whitespace=False)
            label_checks=[]
            for label in single_edits(VALIDITY_SECONDS):
                test=copy.deepcopy(value);test['validity']=label;actual=accepted(grammar,json.dumps(test));wanted=label in VALIDITY_SECONDS
                if actual!=wanted:raise AssertionError(('label_language',index,label,actual,wanted))
                try:executable=compile_plan_v4_for_context(test,context,genome);independent=True
                except InvalidPlan:independent=False
                if independent!=wanted:raise AssertionError(('label_admission',label))
                if wanted and executable['expires']!=context['time']+VALIDITY_SECONDS[label]:raise AssertionError('duration decode')
                label_checks.append(label)
            variants=[]
            def variant(name,plan,expected):variants.append((name,plan,expected))
            reflected=copy.deepcopy(value);reflected['reflection']={'summary':'Need fresh local evidence.','evidence_ids':[],'task_ids':[]};variant('optional_reflection',reflected,True)
            for name,op,arguments in [('unknown_task','request',['g0','invented_task']),('unknown_observation','transmit',['g0','invented_observation']),('unknown_peer','transmit',['invented_peer','$sample']),('early_handle','inspect',['$sample'])]:
                test=copy.deepcopy(value);test['steps']=[{'op':op,'args':arguments}];variant(name,test,False)
            for coordinate in ('0','0.01','8.25','39.99','40','40.00','40.01','8.001','39.999','01','1e1','-0','8.'):
                test=copy.deepcopy(value);test['steps']=[{'op':'move','args':[coordinate,'18']}];variant('coordinate_'+coordinate,test,coordinate in ('0','0.01','8.25','39.99','40','40.00'))
            test=copy.deepcopy(value);test.pop('validity');test['expires']=context['time']+60;variant('legacy_numeric_expiry',test,False)
            checks=[]
            for name,test,wanted in variants:
                actual=accepted(grammar,json.dumps(test));independent=True
                try:compile_plan_v4_for_context(test,context,genome)
                except InvalidPlan:independent=False
                if actual!=wanted or independent!=wanted:raise AssertionError((name,actual,independent,wanted))
                checks.append({'case':name,'grammar_accepts':actual,'independent_accepts':independent})
            cases.append({'context':'taskless' if not context['tasks'] else 'known_task','body':body,'body_sha256':hashlib.sha256(body.encode()).hexdigest(),
                'prompt_tokens':backend.raw_records[-1]['local_prompt_tokens'],'property_order':list(schema['properties']),
                'label_variant_count':len(label_checks),'label_variants_sha256':hashlib.sha256(json.dumps(label_checks).encode()).hexdigest(),'false_accepts':0,'false_rejects':0,'checks':checks})
        dense=copy.deepcopy(contexts[1]);dense['observations']=[{'id':'o'+str(i).zfill(16),'host':'h'+str(i%24),'sensor':'s'+str(i%24),'acquired':30-i*.1,'x':8.123456789012345,'y':18.98765432109876,'value':.123456789012345,'modality':'level','quality':'unverified'} for i in range(24)]
        dense['tasks']=[dict(dense['tasks'][0],id='t'+str(i),deadline=90+i) for i in range(24)]
        dense['assertions']=[{'sender':'h'+str(i),'time':29.7,'content':'Unverified local summary. '*10} for i in range(8)]
        dense['sent']=['h'+str(i%24)+':o'+str(i).zfill(16) for i in range(32)];dense['neighbors']=[{'id':'h'+str(i),'position':[9.123456789012345,19.98765432109876]} for i in range(1,24)]
        large=copy.deepcopy(DEFAULT_GENOME)
        while True:
            candidate=copy.deepcopy(large);target=min(('delegation','replication','plan'),key=lambda k:len(candidate[k]));candidate[target]+=' Qxz.'
            try:compile_runtime_genome(candidate,lambda s:len(backend.tokenizer.encode(s)))
            except ValueError:break
            large=candidate
        projections=[]
        for label,g in [('pilot',genome),('near_maximum_genome',large)]:
            counter=RuntimePromptCounter(backend.tokenizer,g,model['tokenizer_revision']);selected=copy.deepcopy(dense)
            for clause in g['memory']:selected[clause['store']]=selected[clause['store']][:clause['limit']]
            before=copy.deepcopy(selected);view,receipt=RuntimePolicy(g).project_context(selected,counter)
            if selected!=before or counter(view)>3904:raise AssertionError('projection changed raw stores or exceeded budget')
            projections.append({'genome':label,'genome_tokens':len(backend.tokenizer.encode(canonical(g))),'receipt':receipt,'kept_counts':{k:len(view[k]) for k in ('observations','tasks','assertions','sent')}})
        result={'schema':1,'status':'private_plan_v4_cpu_preflight_passed','actual_model_requests':0,'actual_http_requests':0,'synthetic_interceptions':2,
            'cases':cases,'projections':projections,'tokenizer_revision':model['tokenizer_revision'],
            'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'src/gprme/schema.py',ROOT/'src/gprme/serving.py',ROOT/'src/gprme/prompting.py',ROOT/'src/gprme/runtime_policy.py',Path(__file__)]}}
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with args.out.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
        print(json.dumps({'status':result['status'],'cases':[{k:r[k] for k in ('context','prompt_tokens','label_variant_count','false_accepts','false_rejects')} for r in cases],'projections':[{'genome':r['genome'],'genome_tokens':r['genome_tokens'],'before':r['receipt']['before_tokens'],'after':r['receipt']['after_tokens'],'kept':r['kept_counts']} for r in projections]},indent=2))
    finally:backend.close()
if __name__=='__main__':
    try:main()
    except BaseException as error:
        import sys,traceback
        if '--out' in sys.argv:
            output=Path(sys.argv[sys.argv.index('--out')+1]);failure=output.with_suffix('.failure.json')
            output.parent.mkdir(parents=True,exist_ok=True)
            if not failure.exists():
                with failure.open('x') as stream:json.dump({'status':'cpu_preflight_failed','actual_model_requests':0,'error':str(error),'traceback':traceback.format_exc(),'script_sha256':sha(Path(__file__))},stream,indent=2)
        raise

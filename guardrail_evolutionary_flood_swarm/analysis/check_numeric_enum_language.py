#!/usr/bin/env python3
"""CPU-only exhaustive nearby-domain check; preserve exact HTTP schema order."""
import argparse,copy,gzip,hashlib,importlib.metadata,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    import xgrammar as xgr
    from transformers import AutoTokenizer
    m=json.loads((ROOT/'data/manifests/local_model.json').read_text());tok=AutoTokenizer.from_pretrained(m['local_path'],local_files_only=True)
    vocab=json.loads((Path(m['local_path'])/'config.json').read_text())['vocab_size']
    compiler=xgr.GrammarCompiler(xgr.TokenizerInfo.from_huggingface(tok,vocab_size=vocab),max_threads=1)
    def accepts(compiled,text):
        matcher=xgr.GrammarMatcher(compiled,terminate_without_stop_token=True)
        for token in tok.encode(text,add_special_tokens=False):
            if not matcher.accept_token(token):return False
        return matcher.is_terminated()
    cases=[]
    for seed,rid in ((100,'r-22'),(2001,'r-36')):
        path=ROOT/f'work/private_plan_v3/qualification-seed{seed}-attempt0/model_raw.jsonl.gz'
        row=next(json.loads(line) for line in gzip.open(path,'rt') if json.loads(line)['request_id']==rid)
        schema=json.loads(row['request_body'])['response_format']['json_schema']['schema'];expected=schema['properties']['expires']['enum']
        original=row['response']['choices'][0]['message']['content'];compiled=compiler.compile_json_schema(schema,any_whitespace=False)
        exact_accepted=accepts(compiled,original)
        results=[]
        for wire in ('integer','string'):
            candidate=copy.deepcopy(schema)
            if wire=='string':candidate['properties']['expires']={'type':'string','enum':[str(v) for v in expected]}
            grammar=compiler.compile_json_schema(candidate,any_whitespace=False)
            false_accept=[];false_reject=[]
            for value in range(0,301):
                plan={'expires':value if wire=='integer' else str(value),'requires':[],'steps':[{'op':'wait','args':[]}],'fallback':'wait'}
                actual=accepts(grammar,json.dumps(plan));wanted=value in expected
                if actual and not wanted:false_accept.append(value)
                if wanted and not actual:false_reject.append(value)
            results.append({'wire':wire,'tested_domain_inclusive':[0,300],
                'false_accepts':false_accept,'false_rejects':false_reject})
        cases.append({'seed':seed,'request':rid,'request_body_sha256':row['request_body_sha256'],
            'exact_original_output_accepted':exact_accepted,'enum_min':min(expected),'enum_max':max(expected),
            'exact_property_order':list(schema['properties']),'variants':results,
            'standalone_numeric_grammar':str(xgr.Grammar.from_json_schema(schema['properties']['expires'],any_whitespace=False))})
    result={'schema':1,'zero_model_requests':True,'xgrammar_version':importlib.metadata.version('xgrammar'),
        'tokenizer_revision':m['tokenizer_revision'],'script_sha256':sha(Path(__file__)),'cases':cases,
        'correction':'Earlier offline rejection used the sorted request mapping, which changed grammar property order; exact request_body schemas accept the offending live output. Compare exact body order, never the sorted mapping for token grammar.',
        'scope':'String enum language is a prospective CPU diagnostic only; no runtime wire-format change or live string-schema test occurred.'}
    with args.out.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()

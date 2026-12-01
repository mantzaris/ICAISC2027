#!/usr/bin/env python3
"""Observed variation in the closed mixed pilot; no new model requests."""
import argparse,collections,hashlib,importlib,importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TYPED=('version','roles','triggers','memory','message_priorities')
TEXT=('delegation','replication','plan')
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def distance(a,b):
    """Exact unit-cost character Levenshtein distance, bit-vector algorithm."""
    if not a:return len(b)
    masks={}
    for i,ch in enumerate(a):masks[ch]=masks.get(ch,0)|(1<<i)
    positive=~0;negative=0;score=len(a);high=1<<(len(a)-1)
    for ch in b:
        equal=masks.get(ch,0);vertical=equal|negative
        horizontal=(((equal&positive)+positive)^positive)|equal
        ph=negative|~(horizontal|positive);mh=positive&horizontal
        if ph&high:score+=1
        elif mh&high:score-=1
        ph=(ph<<1)|1;mh<<=1;positive=mh|~(vertical|ph);negative=ph&vertical
    return score

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    require=lambda condition: condition or (_ for _ in ()).throw(AssertionError('mutation evidence mismatch'))
    # Independent tiny DP oracle checks the analysis metric, not model behavior.
    def dp(a,b):
        row=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            new=[i]
            for j,y in enumerate(b,1):new.append(min(new[-1]+1,row[j]+1,row[j-1]+(x!=y)))
            row=new
        return row[-1]
    words=['','a','ab','ba','abc','kitten','sitting','repeated repeated','different']
    require(all(distance(a,b)==dp(a,b) for a in words for b in words))
    directory=ROOT/'work/local_pilot/mixed-1000-attempt0';manifest=json.loads((directory/'manifest.json').read_text())
    require(manifest['status']=='completed_workload')
    for name,expected in manifest['artifact_sha256'].items():require(sha(directory/name)==expected)
    source=directory/'source_snapshot/src/gprme'
    for part in ('schema.py','__init__.py'):require(sha(source/part)==manifest['source_sha256']['src/gprme/'+part])
    package='_mutation_diversity_frozen';spec=importlib.util.spec_from_file_location(package,source/'__init__.py',submodule_search_locations=[str(source)])
    module=importlib.util.module_from_spec(spec);sys.modules[package]=module;spec.loader.exec_module(module)
    compiler=importlib.import_module(package+'.schema').compile_genome
    records=[json.loads(line) for line in (directory/'requests.jsonl').read_text().splitlines()];mutations=[r for r in records if r['kind']=='mutation'];require(len(mutations)==100)
    variants={};parents={};fields=collections.Counter();distance_counts=collections.Counter();identity=0;typed_changed=0;tokens=[0,0];seeds=[]
    for row in mutations:
        require(row['server_request'] and row['status']=='completed' and not row['truncated'])
        request=json.loads(row['request_body']);require(request==row['request'])
        parent=json.loads(request['messages'][1]['content'])['parent'];child=compiler(row['raw'])
        require(json.loads(row['raw'])==child and row['response']['choices'][0]['message']['content']==row['raw'])
        parent_hash=digest(parent);child_hash=digest(child);parents[parent_hash]=parent
        changes=[key for key in parent if parent[key]!=child[key]];fields.update(changes)
        is_identity=child==parent;identity+=is_identity;typed_changed+=any(key in TYPED for key in changes)
        if child_hash not in variants:
            d=distance(canonical(parent),canonical(child))
            variants[child_hash]={'sha256':child_hash,'parent_sha256':parent_hash,'canonical_character_edit_distance':d,
                'changed_fields':changes,'changed_values':{key:{'parent':parent[key],'proposal':child[key]} for key in changes},'request_ids':[]}
        variant=variants[child_hash];require(variant['parent_sha256']==parent_hash);variant['request_ids'].append(row['request_id']);distance_counts[variant['canonical_character_edit_distance']]+=1
        for i,key in enumerate(('prompt_tokens','completion_tokens')):require(row[key]==row['response']['usage'][key]);tokens[i]+=row[key]
        seeds.append(request['seed'])
    values=sorted(variants.values(),key=lambda v:(-len(v['request_ids']),v['sha256']))
    for v in values:v['count']=len(v['request_ids'])
    result={'schema':1,'status':'closed_mixed_pilot_mutation_diversity_audited','actual_new_model_requests':0,'analysis_sha256':sha(Path(__file__)),
        'source_directory':str(directory),'source_manifest_sha256':sha(directory/'manifest.json'),'raw_requests_sha256':sha(directory/'requests.jsonl'),
        'mutation_requests':len(mutations),'compile_valid':len(mutations),'exact_parent_identity':identity,'nonidentity':len(mutations)-identity,
        'unique_canonical_genomes':len(variants),'unique_parent_genomes':len(parents),'typed_field_change_requests':typed_changed,
        'free_text_only_change_requests':len(mutations)-identity-typed_changed,'changed_field_counts':dict(fields),
        'canonical_character_edit_distance_histogram':dict(sorted(distance_counts.items())),
        'input_tokens':tokens[0],'output_tokens':tokens[1],'unique_generation_seeds':len(set(seeds)),'seed_min':min(seeds),'seed_max':max(seeds),
        'variants':values,'parent_genomes':parents,
        'interpretation':'Compilation succeeded but33 identity copies and zero typed-field mutations do not establish useful search. Nineteen canonical genomes show textual instruction variation; their service effects were not evaluated in this workload.',
        'cost_scope':'Tokens are summed from retained mutation HTTP usage. No mutation-only GPU seconds are inferred from concurrent mixed-workload latencies.',
        'selection_scope':'All100 declared mutation calls included; no output discarded, repaired or treated as an uncharged retry.'}
    with args.out.open('x') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({k:result[k] for k in ('status','mutation_requests','exact_parent_identity','unique_canonical_genomes','typed_field_change_requests','changed_field_counts','canonical_character_edit_distance_histogram','input_tokens','output_tokens')},indent=2))
if __name__=='__main__':main()

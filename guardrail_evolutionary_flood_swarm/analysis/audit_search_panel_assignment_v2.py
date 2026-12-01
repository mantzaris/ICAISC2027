#!/usr/bin/env python3
"""Independent read-only reconstruction of the retained single panel draw.

Never imports gprme.panel_assignment or random, executes the producer, acquires
entropy, constructs a world, or reads policy outcomes. MT19937 arithmetic below
is an independent Python implementation of the published integer-seed algorithm
and rejection sampler used by CPython3.10.13; the exact retained state is checked.
Reference: https://github.com/python/cpython/blob/v3.10.13/Modules/_randommodule.c
"""
import argparse
import ast
from collections import Counter
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import sysconfig

ROOT=Path(__file__).resolve().parents[1]
ASSIGNMENT_SHA='e691ad46ad99d4366b4ef2be205b4f9a6241cb840c829af302992338d547e8be'
ROLES=('healthy','partition','fault','mixed')
METHODS=('FULL','ORDINARY_QD','SCALAR_EVOLUTION')
ANCHOR=b'"""Pinned panel replay package; no application imports."""\n'
REFERENCE='https://github.com/python/cpython/blob/v3.10.13/Modules/_randommodule.c'


def require(ok,message):
    if not ok:raise ValueError(message)


def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def digest(value):return hashlib.sha256(encoded(value)).hexdigest()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def reference(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}


class IntegerSeedMT:
    """32-bit state recurrence; explicit nonnegative integer seed only.

    This does not call Python's RNG. Seed words are little-endian32-bit chunks;
    output uses the MT19937 twist/temper recurrence and upper-bit rejection.
    """
    def __init__(self,seed):
        require(type(seed) is int and seed>=0,'explicit nonnegative integer seed required')
        mask=(1<<32)-1
        words=[(seed>>(32*i))&mask for i in range(max(1,(seed.bit_length()+31)//32))]
        state=[19650218]
        for i in range(1,624):state.append((1812433253*(state[-1]^(state[-1]>>30))+i)&mask)
        cursor=1;word=0
        for _ in range(max(624,len(words))):
            previous=state[cursor-1]
            state[cursor]=((state[cursor]^((previous^(previous>>30))*1664525))+words[word]+word)&mask
            cursor+=1;word=(word+1)%len(words)
            if cursor==624:state[0]=state[-1];cursor=1
        for _ in range(623):
            previous=state[cursor-1]
            state[cursor]=((state[cursor]^((previous^(previous>>30))*1566083941))-cursor)&mask
            cursor+=1
            if cursor==624:state[0]=state[-1];cursor=1
        state[0]=1<<31
        self.state=state;self.cursor=624;self.words_consumed=0;self.rejections=0

    def state_record(self):return [3,self.state.copy()+[self.cursor],None]

    def word(self):
        if self.cursor==624:
            for i in range(624):
                mixed=(self.state[i]&0x80000000)|(self.state[(i+1)%624]&0x7fffffff)
                self.state[i]=self.state[(i+397)%624]^(mixed>>1)^(0x9908b0df if mixed&1 else 0)
            self.cursor=0
        value=self.state[self.cursor];self.cursor+=1;self.words_consumed+=1
        value^=value>>11
        value^=(value<<7)&0x9d2c5680
        value^=(value<<15)&0xefc60000
        return value^(value>>18)

    def index(self,size):
        require(type(size) is int and 0<size<=2**31,'bounded positive population size')
        bits=size.bit_length()
        while True:
            candidate=self.word()>>(32-bits)
            if candidate<size:return candidate
            self.rejections+=1


def seed_for(master,kind,panel,method=None,world=None):
    payload={'revision':'search_pairing_v2','stream_master_hex':master,'kind':kind,
             'panel_id':panel,'method':method,'world_id':world}
    return int(hashlib.sha256(encoded(payload)).hexdigest()[:8],16)%(1<<30)


def reconstruct(declaration,intent,bank,assignment):
    """Check every derived field using only the four retained input objects."""
    require(declaration['schema']=='gprme.search_panel_draw.v2' and declaration['status']=='prospectively_declared','prospective declaration')
    require(declaration['evidence_class']=='prospective_randomized_assignment','actual assignment evidence lane')
    require(declaration['methods']==list(METHODS) and declaration['roles']==list(ROLES),'registered method/role order')
    require(declaration['panel_ids']==['P'+str(i) for i in range(5)] and declaration['policy_seeds']==list(range(3100,3105)),'registered five panel/policy order')
    require(declaration['proposal_attempts']==64 and declaration['entropy_bytes']==64 and declaration['model_stream_reservation']==1024,'attempt/entropy/reservation sizes')
    require(declaration['conditioning']=='fixed_train_and_validation_banks' and declaration['draw_algorithm']=='python_random_choice_iid_balanced_with_replacement' and declaration['seed_algorithm']=='sha256_named_labels_low30_v1','registered sampling/stream algorithms')
    require(intent['schema']=='gprme.panel_draw_intent.v2' and intent['declaration_sha256']==digest(declaration),'intent declaration identity')
    require(intent['evidence_class']=='actual_randomized_assignment' and intent['entropy_provider']=='os.urandom','recorded entropy provider/evidence lane')
    require(type(intent['entropy_hex']) is str and len(intent['entropy_hex'])==128,'exact64-byte entropy encoding')
    entropy=bytes.fromhex(intent['entropy_hex']);require(len(entropy)==64,'exact64-byte entropy')
    require(bank['manifest_hash']==digest({k:v for k,v in bank.items() if k!='manifest_hash'}),'bank internal content hash')
    require(len(bank['suites']['TRAIN'])==48 and len(bank['suites']['VALIDATION'])==12 and bank['policy_seeds']==declaration['policy_seeds'],'unchanged bank sizes/cohort')
    train={record['id']:record for record in bank['suites']['TRAIN']}
    require(len(train)==48 and all(row.get('bodies',8)==8 and row.get('horizon',180)==180 for row in train.values()),'registered TRAIN scope')
    populations={role:sorted(key for key,row in train.items() if row['regime']==('host' if role=='fault' else role)) for role in ROLES}
    require(all(len(ids)==12 for ids in populations.values()),'four disjoint twelve-world regime populations')
    rng=IntegerSeedMT(int.from_bytes(entropy[:32],'big'));before=rng.state_record()
    master=entropy[32:].hex();panels={};draws=[];ranges=[];parents=[];emitters=[]
    for p,cohort in zip(declaration['panel_ids'],declaration['policy_seeds']):
        panel={}
        for role in ROLES:
            index=rng.index(len(populations[role]));world=populations[role][index];panel[role]=world
            draws.append({'panel_id':p,'role':role,'index':index,'world_id':world,'world_record_sha256':digest(train[world])})
        parent={m:seed_for(master,'parent',p,m) for m in METHODS}
        mutation={m:seed_for(master,'mutation',p,m) for m in METHODS}
        emitter=seed_for(master,'emitter',p)
        runtime={world:seed_for(master,'runtime',p,world=world) for world in panel.values()}
        parents.extend(parent.values());emitters.append(emitter)
        for family,values in (('mutation',mutation),('runtime',runtime)):
            ranges.extend([value,value+1023,p+'/'+family+'/'+label] for label,value in values.items())
        panels[p]={'policy_seed':cohort,'panel':panel,'panel_sha256':digest(panel),'parent_selection_seeds':parent,
                   'mutation_seeds':mutation,'emitter_seed':emitter,'runtime_generation_seeds':runtime}
    ranges.sort()
    require(len(parents)==len(set(parents))==15 and len(emitters)==len(set(emitters))==5,'parent/emitter collisions; never redraw')
    require(all(left[1]<right[0] for left,right in zip(ranges,ranges[1:])),'overlapping model ranges; never redraw')
    expected={'schema':'gprme.search_panel_assignment.v2','status':'sealed_one_shot_assignment','evidence_class':'actual_randomized_assignment',
        'declaration_sha256':digest(declaration),'bank':declaration['bank'],'conditioning':declaration['conditioning'],'producer_commit':intent['source_commit'],
        'train_records_sha256':digest(bank['suites']['TRAIN']),'validation_records_sha256':digest(bank['suites']['VALIDATION']),
        'panel_master_hex':entropy[:32].hex(),'stream_master_hex':master,'populations':populations,'rng_before':before,'rng_after':rng.state_record(),
        'ordered_draws':draws,'panels':panels,'methods':list(METHODS),'proposal_attempts':64,'model_seed_ranges':ranges,
        'overlap_policy':'with_replacement; repeated worlds and complete panels retained; never outcome-filtered','independent_search_units':5,
        'actual_model_requests':0,'performance_outcomes_accessed':False}
    require(set(assignment)==set(expected)|{'declaration','intent'},'unexpected/missing assignment fields')
    for key,value in expected.items():require(assignment[key]==value,'independent reconstruction differs: '+key)
    counts=Counter(d['world_id'] for d in draws)
    overlaps={a+':'+b:sorted(set(panels[a]['panel'].values())&set(panels[b]['panel'].values()))
              for i,a in enumerate(panels) for b in list(panels)[i+1:]}
    return {'ordered_choices_verified':20,'regime_population_sizes':{r:len(ids) for r,ids in populations.items()},
        'unique_selected_worlds':len(counts),'repeated_world_occurrences':{k:v for k,v in sorted(counts.items()) if v>1},
        'pairwise_shared_worlds':overlaps,'unique_complete_panels':len({v['panel_sha256'] for v in panels.values()}),
        'mt_uint32_words_consumed':rng.words_consumed,'sampler_rejected_four_bit_values':rng.rejections,
        'sampler_rejection_scope':'Internal rejection of values12..15, not an entropy acquisition, alternative panel or outcome-based rejection.',
        'named_seeds_verified':55,'model_ranges_verified':35,'model_range_width':1024,
        'minimum_gap_between_model_ranges':min(right[0]-left[1]-1 for left,right in zip(ranges,ranges[1:])),
        'rng_before_sha256':digest(before),'rng_after_sha256':digest(rng.state_record()),
        'ordered_choices_sha256':digest(draws),'model_seed_ranges_sha256':digest(ranges)}


def source_acquisition_contract(path):
    """Inspect retained code without importing/executing it."""
    tree=ast.parse(Path(path).read_text());draw=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='draw')
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='os' and n.func.attr=='urandom']
    require(len(calls)==1 and len(calls[0].args)==1 and isinstance(calls[0].args[0],ast.Constant) and calls[0].args[0].value==64,'producer explicit entropy call changed')
    require(calls[0] in list(ast.walk(draw)) and not any(isinstance(n,(ast.For,ast.While)) for n in ast.walk(draw)),'explicit draw acquisition is not single-pass')
    source=ast.unparse(draw)
    for text in ("require(not output.exists()", "write_new(output / 'claim.json'", "_capture(declaration_path, declaration, output)",
                 "entropy = fixture_entropy if fixture else os.urandom(64)", "write_new(output / 'intent.json'", "return replay(output)"):
        require(text in source,'producer one-shot control missing: '+text)
    ordered=[source.index(text) for text in ("verify_committed_inputs(","require(not output.exists()", "write_new(output / 'claim.json'", "_capture(", "entropy = fixture_entropy", "write_new(output / 'intent.json'", "return replay(output)")]
    require(ordered==sorted(ordered),'claim/capture/intent/seal ordering changed')
    writer=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='write_new')
    require("path.open('x')" in ast.unparse(writer) and 'os.fsync' in ast.unparse(writer) and '_sync_dir' in ast.unparse(writer),'exclusive durable publication contract')
    return {'explicit_assignment_entropy_calls_in_source':1,'bytes_per_explicit_assignment_entropy_call':64,
        'claimed_output_refuses_new_draw':True,'claim_and_capture_precede_acquisition':True,
        'exclusive_fsynced_intent_precedes_assignment_derivation':True,
        'scope':'Static retained-source control flow and artifact consistency; not an OS syscall trace.'}


def audit(project=ROOT):
    project=Path(project).resolve();folder=project/'work/search_panel_assignment_v2/draw0'
    assignment_path=folder/'assignment.json';require(sha(assignment_path)==ASSIGNMENT_SHA,'audit is pinned to the already sealed assignment')
    expected_files={'assignment.json','bank.json','claim.json','declaration.json','intent.json',
        'source/scripts/draw_search_panels.py','source/src/gprme/panel_assignment.py','source/src/gprme/__init__.py','source/python_random.py'}
    files={str(p.relative_to(folder)):p for p in folder.rglob('*') if p.is_file()}
    require(set(files)==expected_files and not any(p.is_symlink() for p in folder.rglob('*')),'retained draw capture has missing/extra files or links')
    require(sorted(p.name for p in folder.parent.iterdir())==['draw0'],'additional retained draw directory/file requires inspection')
    declaration=read(folder/'declaration.json');intent=read(folder/'intent.json');claim=read(folder/'claim.json');assignment=read(assignment_path);bank=read(folder/'bank.json')
    require(declaration['project_root']==str(project) and declaration['output_directory']==str(folder),'declared draw ownership')
    require(assignment['declaration']==reference(folder/'declaration.json') and assignment['intent']==reference(folder/'intent.json'),'captured intent/declaration reference')
    original=project/'configs/search_panel_pairing_v2.json'
    require(original.read_bytes()==(folder/'declaration.json').read_bytes(),'original declaration differs from retained capture')
    require(declaration['bank']==reference(project/'configs/development_banks.json') and sha(folder/'bank.json')==declaration['bank']['sha256'],'original/captured bank bytes changed')
    require(claim=={'schema':1,'declaration_sha256':digest(declaration),'state':'claimed_before_entropy','source_commit':intent['source_commit']},'retained claim/intent/commit mismatch')
    require(set(intent)=={'schema','declaration_sha256','evidence_class','entropy_provider','entropy_hex','source_commit'},'intent fields differ')
    require(set(declaration['source_sha256'])=={'src/gprme/panel_assignment.py','scripts/draw_search_panels.py'},'standalone producer inventory differs')
    repo=Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],cwd=project,text=True).strip());commit=intent['source_commit']
    committed_checks=[]
    for relative in ('configs/search_panel_pairing_v2.json','configs/development_banks.json',*declaration['source_sha256']):
        actual=project/relative
        captured=folder/('declaration.json' if relative=='configs/search_panel_pairing_v2.json' else 'bank.json' if relative=='configs/development_banks.json' else 'source/'+relative)
        retained=captured.read_bytes()
        if relative in declaration['source_sha256']:require(hashlib.sha256(retained).hexdigest()==declaration['source_sha256'][relative],'captured producer source hash differs: '+relative)
        committed=subprocess.check_output(['git','show',commit+':'+str(actual.relative_to(repo))],cwd=repo)
        require(committed==retained,'producer commit does not contain exact input/source: '+relative)
        committed_checks.append({'path':relative,'sha256':hashlib.sha256(retained).hexdigest()})
    require((folder/'source/src/gprme/__init__.py').read_bytes()==ANCHOR,'inert captured package anchor differs')
    launcher=(folder/'source/scripts/draw_search_panels.py').read_text()
    require("Path(implementation.__file__).resolve()!=ROOT/'src/gprme/panel_assignment.py'" in launcher and "sys.path.insert(0,str(ROOT/'src'))" in launcher,'captured CLI import-shadow guard differs')
    module=folder/'source/python_random.py';stdlib=Path(sysconfig.get_path('stdlib'))/'random.py'
    require(sha(module)==declaration['random_module_sha256']==sha(stdlib),'captured/installed Python random.py differs')
    python_version='.'.join(str(v) for v in sys.version_info[:3]);require(python_version==declaration['python_version'],'declared Python version differs')
    random_ast=ast.parse(module.read_text())
    require(any(isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_inst' for t in n.targets) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='Random' and not n.value.args for n in random_ast.body),'documented unrelated module-global RNG initialization changed')
    launch=project/'work/search-panel-draw-v2-launch.log';record=read(launch)
    require(record=={'status':'sealed_one_shot_assignment','assignment':reference(assignment_path),'panel_ids':declaration['panel_ids'],
                    'actual_model_requests':0,'entropy_draws_in_this_invocation':1},'single retained launch receipt differs')
    reconstruction=reconstruct(declaration,intent,bank,assignment)
    inventory={name:{'sha256':sha(path),'bytes':path.stat().st_size} for name,path in sorted(files.items())}
    extension=importlib.util.find_spec('_random').origin
    result={'schema':'gprme.independent_panel_draw_audit.v1','status':'passed_independent_artifact_reconstruction',
        'assignment':reference(assignment_path),'auditor':reference(__file__),'producer_commit':commit,
        'original_declaration':reference(original),'original_bank':declaration['bank'],'retained_launch':reference(launch),
        'committed_input_source_checks':committed_checks,'captured_inventory':inventory,'captured_files':len(inventory),
        'captured_bytes':sum(v['bytes'] for v in inventory.values()),'retained_draw_directories':['draw0'],
        'retained_assignment_intents':1,'recorded_assignment_entropy_bytes':64,
        'acquisition_contract':source_acquisition_contract(folder/'source/src/gprme/panel_assignment.py'),
        'reconstruction':reconstruction,'python_identity':{'declared_version':python_version,'random_module_sha256':sha(module),
            'current_interpreter':reference(sys.executable),'current_random_extension':reference(extension),
            'historical_binary_binding':False,'scope':'Declaration pins Python version and random.py bytes. Current binary hashes are audit-time observations; no historical C-extension/executable capture was declared.'},
        'algorithm_reference':REFERENCE,'audit_performed_entropy_acquisitions':0,'audit_performed_panel_draws':0,
        'actual_model_requests':0,'policy_episodes':0,'performance_outcomes_accessed':False,
        'limits':['A retained os.urandom label, Git source, claim and launch receipt cannot prove OS entropy quality/history or rule out deleted/unlogged prior attempts.',
            'One draw means one explicit64-byte assignment acquisition. Captured random.py also initializes an unrelated global Random() on import; interpreter/hash seeding can use OS entropy. Neither global state feeds this explicitly seeded panel sequence.',
            'No extra assignment artifact is present in the declared draw parent; this is not a machine-wide or historical no-extra-draw proof.',
            'Exact20choice/state reconstruction and named-seed checks establish artifact consistency, not empirical independence, inferential coverage, policy quality, search adequacy or confirmatory freeze.']}
    require({name:sha(path) for name,path in files.items()}=={name:value['sha256'] for name,value in inventory.items()},'retained bytes changed during audit')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path);args=parser.parse_args()
    result=audit()
    if args.output:
        target=args.output.resolve();require(ROOT in target.parents and ROOT/'work/search_panel_assignment_v2' not in target.parents,'audit output must stay in project outside sealed draw tree')
        data=encoded(result)+b'\n'
        if target.exists():require(target.read_bytes()==data,'existing audit receipt differs; preserve it and use a new path')
        else:
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
            fd=os.open(target.parent,os.O_RDONLY)
            try:os.fsync(fd)
            finally:os.close(fd)
    print(json.dumps({'status':result['status'],'assignment_sha256':result['assignment']['sha256'],
        'reconstruction':result['reconstruction'],'entropy_acquisitions':0,'panel_draws':0,'actual_model_requests':0},indent=2))


if __name__=='__main__':main()

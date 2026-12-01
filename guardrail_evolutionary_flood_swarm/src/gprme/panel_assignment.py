"""One-shot, source-bound balanced TRAIN panel overlays; no policy outcomes."""
from __future__ import annotations
import copy,hashlib,json,os,platform,random,subprocess
from pathlib import Path

SCHEMA='gprme.search_panel_assignment.v2'
DECLARATION_SCHEMA='gprme.search_panel_draw.v2'
METHODS=('FULL','ORDINARY_QD','SCALAR_EVOLUTION')
ROLES=('healthy','partition','fault','mixed')
SOURCE_ROOT=Path(__file__).resolve().parents[2]
ARCHIVE_INIT=b'"""Pinned panel replay package; no application imports."""\n'

def require(ok,message):
    if not ok:raise ValueError(message)
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def reference(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}
def checked(ref):
    require(type(ref) is dict and set(ref)=={'path','sha256'},'exact path/hash reference required')
    require(Path(ref['path']).is_file() and sha(ref['path'])==ref['sha256'],'referenced bytes changed')
    return read(ref['path'])
def _sync_dir(path):
    fd=os.open(path,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def write_new(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as stream:
        stream.write(canonical(value)+'\n');stream.flush();os.fsync(stream.fileno())
    _sync_dir(path.parent)
def _copy(source,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as stream:stream.write(Path(source).read_bytes());stream.flush();os.fsync(stream.fileno())
    _sync_dir(target.parent)

def validate_declaration(declaration,*,check_sources=True):
    require(declaration.get('schema')==DECLARATION_SCHEMA and declaration.get('status')=='prospectively_declared','prospective panel declaration required')
    require(declaration['evidence_class'] in ('prospective_randomized_assignment','synthetic_panel_fixture'),'unknown draw evidence lane')
    require(declaration['methods']==list(METHODS) and declaration['policy_seeds']==list(range(3100,3105)),'fixed searched-method cohort changed')
    require(declaration['panel_ids']==['P'+str(i) for i in range(5)] and declaration['roles']==list(ROLES),'fixed draw order changed')
    require(declaration['proposal_attempts']==64 and declaration['entropy_bytes']==64,'registered attempts/entropy size changed')
    require(declaration['conditioning']=='fixed_train_and_validation_banks','explicit fixed-bank estimand required')
    require(declaration['draw_algorithm']=='python_random_choice_iid_balanced_with_replacement','unknown panel draw algorithm')
    require(declaration['seed_algorithm']=='sha256_named_labels_low30_v1' and declaration['model_stream_reservation']==1024,'unknown seed mapping')
    require(declaration['python_version']==platform.python_version() and declaration['random_module_sha256']==sha(random.__file__),'Python/random implementation changed')
    root=Path(declaration['project_root']).resolve();output=Path(declaration['output_directory']).resolve()
    require(root/'work' in output.parents,'panel output must stay in project work')
    bank=checked(declaration['bank'])
    require(bank['manifest_hash']==digest({k:v for k,v in bank.items() if k!='manifest_hash'}),'bank content hash changed')
    require(len(bank['suites']['TRAIN'])==48 and len(bank['suites']['VALIDATION'])==12,'original development bank size changed')
    require(bank['policy_seeds']==declaration['policy_seeds'],'original policy cohort changed')
    train={r['id']:r for r in bank['suites']['TRAIN']};require(len(train)==48,'duplicate TRAIN ID')
    populations={role:sorted(i for i,r in train.items() if r['regime']==('host' if role=='fault' else role)) for role in ROLES}
    require(all(len(v)==12 for v in populations.values()),'balanced twelve-world regime populations required')
    require(all(r.get('bodies',8)==8 and r.get('horizon',180)==180 for r in train.values()),'registered reference world scope changed')
    require(set(declaration['source_sha256'])=={'src/gprme/panel_assignment.py','scripts/draw_search_panels.py'},'exact draw source inventory required')
    require(sha(__file__)==declaration['source_sha256']['src/gprme/panel_assignment.py'],'executing panel implementation differs; use isolated archived replay')
    if check_sources:
        for name,value in declaration['source_sha256'].items():require(sha(SOURCE_ROOT/name)==value,'draw source changed: '+name)
    return bank,train,populations

def named_seed(master_hex,kind,panel_id,method=None,world_id=None):
    labels={'revision':'search_pairing_v2','stream_master_hex':master_hex,'kind':kind,
            'panel_id':panel_id,'method':method,'world_id':world_id}
    return int.from_bytes(hashlib.sha256(canonical(labels).encode()).digest()[:4],'big') & 0x3fffffff

def derive(declaration,intent):
    bank,train,populations=validate_declaration(declaration,check_sources=False)
    require(intent['schema']=='gprme.panel_draw_intent.v2' and intent['declaration_sha256']==digest(declaration),'draw intent declaration mismatch')
    evidence='actual_randomized_assignment' if declaration['evidence_class']=='prospective_randomized_assignment' else 'synthetic_panel_fixture'
    require(intent['evidence_class']==evidence and intent['entropy_provider']==('os.urandom' if evidence=='actual_randomized_assignment' else 'explicit_synthetic_fixture'),'entropy provenance differs')
    entropy=bytes.fromhex(intent['entropy_hex']);require(len(entropy)==64,'exact64-byte recorded entropy required')
    rng=random.Random(int.from_bytes(entropy[:32],'big'));before=json.loads(json.dumps(rng.getstate()));stream=entropy[32:].hex()
    panels={};draws=[];ranges=[];family_seeds={'parent':set(),'emitter':set()}
    for panel_id,policy_seed in zip(declaration['panel_ids'],declaration['policy_seeds']):
        worlds={}
        for role in ROLES:
            choices=populations[role];world=rng.choice(choices);worlds[role]=world
            draws.append({'panel_id':panel_id,'role':role,'index':choices.index(world),'world_id':world,'world_record_sha256':digest(train[world])})
        parents={m:named_seed(stream,'parent',panel_id,m) for m in METHODS}
        mutation={m:named_seed(stream,'mutation',panel_id,m) for m in METHODS}
        emitter=named_seed(stream,'emitter',panel_id)
        runtime={w:named_seed(stream,'runtime',panel_id,world_id=w) for w in worlds.values()}
        for value in parents.values():
            require(value not in family_seeds['parent'],'parent RNG seed collision; no redraw');family_seeds['parent'].add(value)
        require(emitter not in family_seeds['emitter'],'emitter RNG seed collision; no redraw');family_seeds['emitter'].add(emitter)
        for kind,entries in [('mutation',mutation),('runtime',runtime)]:
            for label,value in entries.items():ranges.append((value,value+1023,panel_id+'/'+kind+'/'+label))
        panels[panel_id]={'policy_seed':policy_seed,'panel':worlds,'panel_sha256':digest(worlds),
            'parent_selection_seeds':parents,'mutation_seeds':mutation,'emitter_seed':emitter,'runtime_generation_seeds':runtime}
    ordered=sorted(ranges)
    require(all(a[1]<b[0] for a,b in zip(ordered,ordered[1:])),'independent model seed ranges overlap; no redraw')
    return {'schema':SCHEMA,'status':'sealed_one_shot_assignment','evidence_class':evidence,
        'declaration_sha256':digest(declaration),'bank':declaration['bank'],'conditioning':declaration['conditioning'],'producer_commit':intent.get('source_commit'),
        'train_records_sha256':digest(bank['suites']['TRAIN']),'validation_records_sha256':digest(bank['suites']['VALIDATION']),
        'panel_master_hex':entropy[:32].hex(),'stream_master_hex':stream,'populations':populations,
        'rng_before':before,'rng_after':json.loads(json.dumps(rng.getstate())),'ordered_draws':draws,'panels':panels,
        'methods':list(METHODS),'proposal_attempts':64,'model_seed_ranges':[list(row) for row in ordered],
        'overlap_policy':'with_replacement; repeated worlds and complete panels retained; never outcome-filtered',
        'independent_search_units':5,'actual_model_requests':0,'performance_outcomes_accessed':False}

def _capture(declaration_path,declaration,output):
    _copy(declaration_path,output/'declaration.json');_copy(declaration['bank']['path'],output/'bank.json')
    for name,value in declaration['source_sha256'].items():
        _copy(SOURCE_ROOT/name,output/'source'/name)
        require(sha(output/'source'/name)==value,'draw source changed during capture')
    anchor=output/'source/src/gprme/__init__.py'
    with anchor.open('xb') as stream:stream.write(ARCHIVE_INIT);stream.flush();os.fsync(stream.fileno())
    _sync_dir(anchor.parent)
    _copy(random.__file__,output/'source/python_random.py')
    require(sha(output/'source/python_random.py')==declaration['random_module_sha256'],'random module changed during capture')

def verify_committed_inputs(declaration_path,declaration):
    """Refuse entropy until exact declaration and source bytes exist in Git."""
    root=Path(declaration['project_root']).resolve()
    require(SOURCE_ROOT==root,'a new actual draw must use the reviewed project source; archived copies are replay-only')
    repo=Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],cwd=root,text=True).strip())
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    for path in [Path(declaration_path).resolve()]+[root/name for name in declaration['source_sha256']]:
        relative=path.relative_to(repo)
        committed=subprocess.check_output(['git','show',commit+':'+str(relative)],cwd=repo,stderr=subprocess.DEVNULL)
        require(hashlib.sha256(committed).hexdigest()==sha(path),'uncommitted draw declaration/source; coordinator must review and commit before entropy')
    return commit

def draw(declaration_path,*,fixture_entropy=None):
    declaration=read(declaration_path);validate_declaration(declaration)
    fixture=declaration['evidence_class']=='synthetic_panel_fixture'
    require((fixture_entropy is not None)==fixture,'actual entropy cannot be supplied/replaced through fixture API')
    require(not fixture or isinstance(fixture_entropy,bytes) and len(fixture_entropy)==64,'explicit64-byte fixture required')
    source_commit=None if fixture else verify_committed_inputs(declaration_path,declaration)
    output=Path(declaration['output_directory']);require(not output.exists(),'draw directory already claimed; use recorded-intent replay, never redraw')
    output.mkdir(parents=True);_sync_dir(output.parent)
    write_new(output/'claim.json',{'schema':1,'declaration_sha256':digest(declaration),'state':'claimed_before_entropy','source_commit':source_commit})
    _capture(declaration_path,declaration,output)
    # A crash after this acquisition but before durable intent leaves a claim
    # without an intent: it is unresolved and cannot obtain replacement entropy.
    entropy=fixture_entropy if fixture else os.urandom(64)
    intent={'schema':'gprme.panel_draw_intent.v2','declaration_sha256':digest(declaration),
        'evidence_class':'synthetic_panel_fixture' if fixture else 'actual_randomized_assignment',
        'entropy_provider':'explicit_synthetic_fixture' if fixture else 'os.urandom','entropy_hex':entropy.hex(),'source_commit':source_commit}
    write_new(output/'intent.json',intent)
    return replay(output)

def replay(output,*,create_missing=True):
    output=Path(output);declaration=read(output/'declaration.json');validate_declaration(declaration,check_sources=False)
    claim=read(output/'claim.json')
    require(set(claim)=={'schema','declaration_sha256','state','source_commit'} and claim['schema']==1 and claim['declaration_sha256']==digest(declaration) and claim['state']=='claimed_before_entropy','draw claim differs')
    require((output/'intent.json').is_file(),'claimed draw has no durable intent; unknown entropy work, no automatic redraw')
    require(sha(output/'bank.json')==declaration['bank']['sha256'],'captured original bank changed')
    for name,value in declaration['source_sha256'].items():require(sha(output/'source'/name)==value,'captured draw code changed')
    require((output/'source/src/gprme/__init__.py').read_bytes()==ARCHIVE_INIT,'captured replay package anchor changed')
    require(sha(output/'source/python_random.py')==declaration['random_module_sha256'],'captured random implementation changed')
    intent=read(output/'intent.json');require(intent['source_commit']==claim['source_commit'],'intent/capture Git identity differs');assignment=derive(declaration,intent)
    assignment.update({'declaration':reference(output/'declaration.json'),'intent':reference(output/'intent.json')})
    path=output/'assignment.json'
    if path.exists():require(read(path)==assignment,'existing assignment differs from recorded-intent replay')
    else:
        require(create_missing,'read-only assignment verification requires an existing seal')
        write_new(path,assignment)
    return assignment

def load_assignment(ref,*,fixture=False):
    assignment=checked(ref)
    require(assignment.get('schema')==SCHEMA,'versioned panel overlay required')
    require(assignment['evidence_class']==('synthetic_panel_fixture' if fixture else 'actual_randomized_assignment'),'synthetic assignment cannot authorize actual search')
    require(replay(Path(ref['path']).parent,create_missing=False)==assignment,'assignment replay differs')
    return assignment

def assignment_for(ref,method,policy_seed,bank_reference=None,*,fixture=False):
    require(method in METHODS,'only searched methods have a panel-draw factor')
    assignment=load_assignment(ref,fixture=fixture)
    if bank_reference is not None:require(bank_reference==assignment['bank'],'original bank reference changed')
    matches=[(key,value) for key,value in assignment['panels'].items() if value['policy_seed']==policy_seed]
    require(len(matches)==1,'unregistered policy label');panel_id,p=matches[0]
    return {'panel_draw_id':panel_id,'panel':copy.deepcopy(p['panel']),
        'parent_selection_seed':p['parent_selection_seeds'][method],'mutation_seed':p['mutation_seeds'][method],
        'emitter_seed':p['emitter_seed'],'runtime_generation_seeds':copy.deepcopy(p['runtime_generation_seeds']),
        'assignment_sha256':ref['sha256'],'bank_sha256':assignment['bank']['sha256']}

def validate_search_identity(identity,panel_config,operator_contract=None,*,fixture=False):
    expected=assignment_for(identity['panel_assignment'],identity['method'],identity['policy_seed'],identity['bank'],fixture=fixture)
    require(identity['panel_draw_id']==expected['panel_draw_id'] and identity['parent_selection_seed']==expected['parent_selection_seed'],'actual search replicate/parent RNG mapping differs')
    require(identity['proposal_limit']==64,'registered64-attempt search scope changed')
    require(panel_config['panel']==expected['panel'],'actual overlay panel differs')
    bank=checked(identity['bank']);worlds={row['id']:row for row in bank['suites']['TRAIN']}
    for world,seed in expected['runtime_generation_seeds'].items():
        configured=panel_config['worlds'][world]
        require(configured['generation_seed']==seed,'runtime common random numbers differ')
        require(configured['seed']==worlds[world]['seed'] and configured['regime']==worlds[world]['regime'],'actual searched world differs from immutable bank')
    contract=operator_contract if operator_contract is not None else identity['operator_contract']
    require(contract['seed']==expected['mutation_seed'] and contract['target_emitter']['seed']==expected['emitter_seed'],'mutation/emitter stream mapping differs')
    return expected

"""Registered pseudo-random environmental keys; no policy or outcome access."""
from copy import deepcopy
from dataclasses import asdict
import hashlib,json
from pathlib import Path
from .aggregate import checked,reference,sha
from .schema import canonical,digest
from .banks import ScenarioBank

RULE='fixed_registered_block_distinct_exogenous_seed_v1'
DOMAIN='gprme.validation.environment.v1'


def require(value,message):
    if not value:raise ValueError(message)


def derive_seed(bank_sha256,block_id,realization):
    require(type(realization) is int and realization in (0,1),'registered realization0/1 required')
    body={'domain':DOMAIN,'bank_sha256':bank_sha256,'block_id':block_id,'realization':realization}
    raw=hashlib.sha256(canonical(body).encode()).digest()
    return {'derivation':body,'derivation_sha256':raw.hex(),'world_seed':int.from_bytes(raw[:8],'big')&((1<<63)-1)}


def verify_source(declaration):
    source=checked(declaration['construction_source'])
    actual={p.name:sha(p) for p in Path(__file__).resolve().parent.glob('*.py')}
    require(source['source_sha256']==actual,'complete construction source changed before any world construction')
    require(source.get('evidence_class')=='source_inventory_before_world_construction','construction source inventory must precede worlds')
    require({'validation_realizations.py','world.py','engine.py','network.py','schema.py','native_evaluation.py'}<=set(actual),'constructor/stochastic implementation source missing')
    for item in source['files'].values():require(Path(item['path']).is_file() and sha(item['path'])==item['sha256'],'captured construction source changed')
    require({k:v['sha256'] for k,v in source['files'].items()}==actual,'source-file inventory differs')
    return source


def build_registry(declaration,*,fixture=False):
    """Construct records once; collisions abort, without salts or retries."""
    require(declaration['schema']=='gprme.validation_environment_design.v1' and declaration['status']=='reviewed_before_validation_outcomes','reviewed prospective design required')
    require(declaration['rule']==RULE and declaration['domain']==DOMAIN,'registered derivation rule differs')
    require(declaration['realization_ids']==[0,1] and declaration['policy_dispatch_authorized'] is False,'CPU-only paired realization construction')
    source=verify_source(declaration)
    document=checked(declaration['common_bank']);bank=ScenarioBank(declaration['common_bank']['path'])
    records=document['suites']['VALIDATION'];require(fixture or len(records)==12,'unchanged12 VALIDATION blocks required')
    require(declaration['block_order']==[r['id'] for r in records],'registered block order differs')
    excluded={r['seed'] for rows in document['suites'].values() for r in rows};seen=set();scenarios=set();blocks={}
    # All seed collisions checked before constructing even one base world.
    seeds={(r['id'],n):derive_seed(declaration['common_bank']['sha256'],r['id'],n) for r in records for n in (0,1)}
    for value in seeds.values():
        seed=value['world_seed'];require(seed not in excluded and seed not in seen,'environmental seed collision; no retry');seen.add(seed)
    for record in records:
        base=json.loads(canonical(asdict(bank.world(record['id']))));block={'bank_record':record,'base_world':base,
            'block_sha256':digest({'bank_record':record,'base_world':base}),'realizations':{}}
        for n in (0,1):
            row=deepcopy(seeds[record['id'],n]);world=deepcopy(base);world['seed']=row['world_seed'];scenario=digest(world)
            require(scenario not in scenarios,'scenario collision; no retry');scenarios.add(scenario)
            row.update(world=world,scenario_sha256=scenario);block['realizations'][str(n)]=row
        blocks[record['id']]=block
    return {'schema':'gprme.validation_realizations.v1','status':'prospective_before_validation_outcomes','common_bank':declaration['common_bank'],
            'rule':RULE,'realization_ids':[0,1],'construction_source':declaration['construction_source'],
            'design_sha256':digest(declaration),'blocks':blocks,
            'environmental_scope':'Registered pseudo-random sensor/network keys conditional on unchanged base geometry/tasks/faults; not independent random layouts.',
            'actual_model_requests':0,'policy_episodes':0,'outcomes_accessed':False}


def audit_registry(declaration,registry,*,fixture=False):
    expected=build_registry(declaration,fixture=fixture)
    require(registry==expected,'registered realization bytes differ from deterministic source-bound construction')
    require(sha(declaration['common_bank']['path'])==declaration['common_bank']['sha256'],'original bank bytes changed')
    pairs=[]
    for block,value in registry['blocks'].items():
        left,right=(value['realizations'][str(r)] for r in (0,1))
        require(left['world_seed']!=right['world_seed'] and left['scenario_sha256']!=right['scenario_sha256'],'not distinct environmental realizations')
        for row in (left,right):
            copy=deepcopy(row['world']);copy['seed']=value['base_world']['seed'];require(copy==value['base_world'],'non-seed base fields changed')
        pairs.append({'block':block,'world_seeds':[left['world_seed'],right['world_seed']],'scenario_sha256':[left['scenario_sha256'],right['scenario_sha256']]})
    return {'status':'passed_source_bound_environment_registry','design_sha256':digest(declaration),'registry_sha256':digest(registry),
            'paired_blocks':len(pairs),'realizations_per_block':2,'pairs':pairs,'actual_model_requests':0,'policy_episodes':0,
            'stochastic_keys':'Engine sensor RNG/observation IDs and Network loss/delay/duplication use replaced World.seed; generation/action seeds are not changed.',
            'scope':'Construction consistency only; no performance, independence-of-layout, finalist or inferential qualification claim.'}

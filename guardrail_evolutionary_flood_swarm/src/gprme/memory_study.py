"""Prospectively frozen, training-free memory study with isolated evidence."""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import random
from .aggregate import sha,reference,checked
from .schema import digest,Observation,Task
from .world import development_world
from .native_evaluation import world_from_record
from .selection_evaluation import ValidationWorker
from .evidence_memory import ARMS,EvidenceMemoryEngine
from .jobs import JobSpec
from .fixed_llm_tuning import artifacts,write_new


def require(ok,message):
    if not ok:raise ValueError(message)


def registry(scope):
    worlds={}
    for seed,regime in zip(scope['world_seeds'],scope['regimes']):
        w=asdict(development_world(seed,8,regime,180.));wid='memory-n8-'+str(seed)
        worlds[wid]={'id':wid,'world':w,'world_sha256':digest(w),'regime':regime,
                     'provenance':'new prespecified seed; unchanged world constructor and geometry'}
    require(len(worlds)==6,'six distinct worlds required')
    return {'schema':'gprme.memory_worlds.v1','worlds':worlds}


def matrix(config):
    scope=checked(config['protocol']);policy=config['policy'];execution=config['worker_contract']['execution']
    blocks=[(i,wid,rep) for i,wid in enumerate(config['world_registry']['worlds']) for rep in range(3)]
    rng=random.Random(scope['execution_order_seed']);rng.shuffle(blocks)
    base=list(ARMS);rng.shuffle(base);rows=[]
    for block,(i,wid,rep) in enumerate(blocks):
        order=base[block%4:]+base[:block%4]
        seed=1800000000+i*20000+rep*2048
        for position,arm in enumerate(order):
            spec=JobSpec('FULL','VALIDATION',wid+'|'+arm,rep,3100,seed,'cpu_reference_v1','measured_wall_clock',policy['genome_sha256'],'BOUND_AT_FREEZE',execution['model_revision'],execution['tokenizer_revision'],config['source_commit'])
            rows.append({'phase':'memory_extension','policy_key':'FULL:3100','policy_sha256':digest(policy),
                         'world_id':wid,'condition':arm,'block_index':block,'position_in_block':position,'generation_repeat':rep,'job':asdict(spec)})
    require(len(rows)==72 and len({digest(x['job']) for x in rows})==72,'fixed 72-row matrix required')
    return {'schema':'gprme.memory_matrix.v1','rows':rows,'world_registry_sha256':digest(config['world_registry']),
            'note':'VALIDATION is the existing exploratory execution namespace; these are fresh fixed evaluation worlds, not policy-selection data.'}


def validate_freeze(config,frozen,rows):
    require(frozen['schema']=='gprme.memory_freeze.v1' and frozen['status']=='FROZEN','missing memory freeze')
    require(frozen['protocol_hash']==digest({k:v for k,v in frozen.items() if k!='protocol_hash'}),'changed freeze')
    require(frozen['configuration_sha256']==digest(config),'changed frozen configuration')
    require(frozen['matrix_sha256']==digest(rows),'changed frozen matrix')
    require(checked(config['protocol'])['status']=='prospectively_declared_before_new_outcomes','unregistered protocol')
    require(len(rows['rows'])==72,'incomplete experiment matrix')
    require(config['policy']['genome_sha256']==digest(config['policy']['genome']),'changed fixed policy')


class MemoryWorker(ValidationWorker):
    def execute_memory(self,row,spec,attempt,directory,policy,world):
        def build(wrapped,raw,out):
            return EvidenceMemoryEngine(world_from_record(world),wrapped,genome=policy['genome'],wall_clock=raw.generative,
                journal=out/'ledger.jsonl',context_token_counter=raw.context_token_counter,memory_arm=row['condition'])
        metrics,costs=self._run(row,spec,attempt,directory,policy,build)
        require(metrics['status'] in ('completed','policy_failed'),'nonpolicy failure cannot be scored')
        require(metrics['model_requests']<=96,'fixed global request cap exceeded')
        metrics.update(memory_arm=row['condition'],generation_repeat=row['generation_repeat'],
                       confirmatory=False,study='memory_extension_v1')
        write_new(Path(directory)/'metrics.json',metrics)
        return {'metrics':metrics,'row':row,'policy_sha256':digest(policy),'world_record_sha256':digest(world),
                'directory':str(directory),'artifacts':artifacts(directory)},costs


def diagnostic_fixtures(seed,count=128):
    """Synthetic memory views, explicitly not trajectories or model outcomes."""
    rng=random.Random(seed);cases=[]
    for index in range(count):
        limit=[2,4,8,8][index%4];tasks=[];observations=[]
        for j in range(4):
            tasks.append(asdict(Task('t'+str(j),rng.choice([60.,80.]),rng.choice([110.,130.,160.]),5.+j*8,5.,rng.choice([1,2]),rng.choice([1,3,5]),max_age=rng.choice([15.,25.,40.]))))
        for j in range(16):
            loc=rng.randrange(4);sensor=rng.randrange(8)
            observations.append(asdict(Observation('o'+str(j),'s'+str(sensor),'h'+str(sensor),rng.choice([65.,75.,85.,95.,99.]),5.+loc*8,5.,rng.random())))
        view={'time':100.,'agent':{'id':'a0'},'tasks':tasks,'observations':sorted(observations,key=lambda o:(-o['acquired'],o['id']))[:limit],'assertions':[],'sent':[]}
        cases.append({'id':'synthetic-private-view-'+str(index),'limit':limit,'available':observations,'view':view})
    return {'schema':'gprme.memory_structural_diagnostics.v1','evidence_class':'synthetic_static_memory_views','seed':seed,'cases':cases,
            'scope':'Prospectively generated selection diagnostics only; no swarm performance, measured trajectory or model intelligence claim.'}

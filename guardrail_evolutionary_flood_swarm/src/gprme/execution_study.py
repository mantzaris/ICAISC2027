"""Prospectively enumerated factorial execution-aware evidence study."""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import random
from .aggregate import checked
from .schema import digest
from .jobs import JobSpec
from .fixed_llm_tuning import artifacts,write_new
from .selection_evaluation import ValidationWorker
from .resilience_study import require
from .execution_evidence import study_scenario,study_genome,ExecutionEvidenceEngine
from .evidence_resilience import world_from_scenario,forwarding_plan

VARIANTS={
 'complete_literal':('evidence_sets','literal',192),
 'certificate_literal':('minimal_certificate','literal',192),
 'complete_compact':('evidence_sets','compact',192),
 'certificate_compact':('minimal_certificate','compact',192),
 'complete_literal384':('evidence_sets','literal',384)}
MAIN=tuple(list(VARIANTS)[:4]);COMPACT=('complete_compact','certificate_compact')


def case_blocks(scope,stage):
    require(stage in ('pilot','evaluation'),'unknown stage')
    seeds=scope['development_seeds'] if stage=='pilot' else scope['evaluation_seeds']
    controls=seeds if stage=='pilot' else seeds[:scope['control_worlds']]
    blocks=[]
    for controller in ('generative','conventional'):
      for index,seed in enumerate(seeds):
        regime='host_failure' if index%2==0 else 'partition'
        for phase,pressure in (('primary','constrained'),('generous','generous')):
          repeats=scope['generation_repeats'] if stage=='evaluation' and phase=='primary' and controller=='generative' else 1
          variants=MAIN if controller=='generative' else COMPACT
          for rep in range(repeats):blocks.append((phase,seed,regime,4,pressure,variants,rep,controller))
        if seed in controls:
          variants=('complete_literal','complete_compact','complete_literal384') if controller=='generative' else ('complete_compact',)
          blocks.append(('nonbinding',seed,regime,6,'generous',variants,0,controller))
          blocks.append(('cap2',seed,regime,2,'constrained',COMPACT,0,controller))
    return blocks


def policy_key(controller,cap,variant):
    selector,encoding,budget=VARIANTS[variant]
    return f'{controller}-b{cap}-{encoding}-{budget}'


def inputs(scope,stage):
    worlds={};policies={}
    for phase,seed,regime,cap,pressure,variants,rep,controller in case_blocks(scope,stage):
        world=study_scenario(seed,regime,cap,pressure,scope['world']);worlds[world['id']]=world
        for variant in variants:
            key=policy_key(controller,cap,variant);selector,encoding,budget=VARIANTS[variant];genome=study_genome(cap)
            policies[key]={'method':'FIXED_LLM' if controller=='generative' else 'CLASSICAL','policy_seed':0,
                'genome':genome,'genome_sha256':digest(genome),'encoding':encoding,'output_cap':budget,
                'construction':'Common manual single-upload instruction; no training or outcome-selected policy.'}
    return {'schema':'gprme.execution_worlds.v1','worlds':worlds},policies


def matrix(config):
    scope=checked(config['protocol']);blocks=case_blocks(scope,config['stage']);rng=random.Random(scope['order_seed']+(config['stage']=='evaluation'));rng.shuffle(blocks)
    orders={};positions={};rows=[]
    for block,(phase,seed,regime,cap,pressure,variants,rep,controller) in enumerate(blocks):
        group=(controller,variants)
        if group not in orders:
            orders[group]=list(variants);rng.shuffle(orders[group]);positions[group]=0
        order=orders[group];shift=positions[group]%len(order);positions[group]+=1
        wid=study_scenario(seed,regime,cap,pressure,scope['world'])['id']
        for position,variant in enumerate(order[shift:]+order[:shift]):
            selector,encoding,budget=VARIANTS[variant];key=policy_key(controller,cap,variant);policy=config['policies'][key]
            generation_seed=1900000000+seed*10+rep*2048
            job=JobSpec(policy['method'],'VALIDATION',f'{phase}|{wid}|{variant}|{controller}',rep,0,generation_seed,
                'cpu_reference_v1','measured_single_decision' if controller=='generative' else 'conventional_reference',
                policy['genome_sha256'],'BOUND_AT_FREEZE',config['worker_contract']['execution']['model_revision'],
                config['worker_contract']['execution']['tokenizer_revision'],config['source_commit'])
            rows.append({'phase':phase,'world_id':wid,'world_seed':seed,'condition':selector,'variant':variant,
                'encoding':encoding,'output_cap':budget,'controller':controller,'policy_key':key,
                'block_index':block,'position_in_block':position,'generation_repeat':rep,'job':asdict(job)})
    require(len({digest(r['job']) for r in rows})==len(rows),'duplicate row')
    return {'schema':'gprme.execution_matrix.v1','rows':rows,'world_registry_sha256':digest(config['world_registry'])}


def validate_freeze(config,freeze,rows):
    require(freeze['status']=='FROZEN' and freeze['schema']=='gprme.execution_freeze.v1','unfrozen study')
    require(freeze['protocol_hash']==digest({k:v for k,v in freeze.items() if k!='protocol_hash'}),'freeze hash')
    require(freeze['configuration_sha256']==digest(config) and freeze['matrix_sha256']==digest(rows),'changed frozen inputs')
    require(matrix(config)==rows,'prospective matrix differs')
    for policy in config['policies'].values():require(policy['genome_sha256']==digest(policy['genome']),'policy changed')


class ExecutionWorker(ValidationWorker):
    def _backend(self,policy,spec):
        from .execution_serving import ExecutionVLLMBackend,ExecutionPromptCounter
        from .native_evaluation import ConventionalBackend
        if self.fixture:return self.backend_factory(policy)
        e=self.execution
        if policy['method']=='FIXED_LLM':
            return ExecutionVLLMBackend(e['endpoint'],e['model'],e['model_revision'],self.model_path,e['tokenizer_revision'],
                genome=policy['genome'],concurrency=e['concurrency'],seed=spec.generation_seed,
                encoding=policy['encoding'],output_cap=policy['output_cap'])
        from transformers import AutoTokenizer
        if not hasattr(self,'_shared_tokenizer'):self._shared_tokenizer=AutoTokenizer.from_pretrained(self.model_path,local_files_only=True,revision=e['tokenizer_revision'])
        counter=ExecutionPromptCounter(self._shared_tokenizer,policy['genome'],e['tokenizer_revision'],policy['encoding'])
        return ConventionalBackend(forwarding_plan,'CLASSICAL',counter,policy['genome'])

    def _validate_backend(self,raw,policy,spec):
        require(raw.name==spec.method and raw.genome==policy['genome'],'method/genome mismatch')
        require(getattr(raw,'context_token_counter',None) is not None and getattr(raw,'timing_mode',None) is None,'context/timing mismatch')
        if spec.method=='CLASSICAL':require(type(raw).__name__=='ConventionalBackend' and not raw.generative,'conventional mismatch');return
        require(type(raw).__name__=='ExecutionVLLMBackend' and raw.generative,'actual local model required')
        c=raw.snapshot_contract()
        for key in ('endpoint','model','model_revision','tokenizer_revision','concurrency','context_tokens','temperature','top_p','top_k','enable_thinking'):
            require(c[key]==self.execution[key],'transport changed '+key)
        require(c['encoding']==policy['encoding'] and c['output_cap']==policy['output_cap'],'encoding/cap mismatch')
        require(c['seed']==spec.generation_seed and c['genome_sha256']==spec.genome_hash,'generation identity mismatch')
        require(c['transport_revision']=='request_scoped_refs_v1','reference transport mismatch')

    def execute_resilience(self,row,spec,attempt,directory,policy,world):
        def build(wrapped,raw,out):
            return ExecutionEvidenceEngine(world_from_scenario(world),wrapped,scenario_record=world,
                selector=row['condition'],output_cap=row['output_cap'],genome=policy['genome'],wall_clock=raw.generative,
                journal=out/'ledger.jsonl',context_token_counter=raw.context_token_counter)
        metrics,costs=self._run(row,spec,attempt,directory,policy,build)
        require(metrics['status'] in ('completed','policy_failed'),'unresolved failure')
        require(metrics['decision_requests']<=1 and metrics['model_requests']<=1,'single-decision budget')
        metrics.update(study='execution_evidence_v1',controller=row['controller'],memory_arm=row['condition'],original_confirmatory=False,
            timing_scope='Measured model completion; shared fast prefix and permanently settled tail; conventional reference ticks.')
        write_new(Path(directory)/'metrics.json',metrics)
        return {'metrics':metrics,'row':row,'policy_sha256':digest(policy),'world_record_sha256':digest(world),
                'directory':str(directory),'artifacts':artifacts(directory)},costs

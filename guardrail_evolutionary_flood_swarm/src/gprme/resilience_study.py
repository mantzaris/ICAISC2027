"""Separate prospective physical-evidence study, reusing settled job accounting."""
from copy import deepcopy
from dataclasses import asdict
import random
from pathlib import Path
from .aggregate import checked
from .evidence_resilience import (ARMS,REGIMES,scenario,policy_genome,
    EvidenceResilienceEngine,world_from_scenario,forwarding_plan)
from .fixed_llm_tuning import artifacts,write_new
from .jobs import JobSpec
from .schema import digest
from .selection_evaluation import ValidationWorker

STRONG=('greedy_coverage','exact_fractional','evidence_sets')


def require(ok,message):
    if not ok:raise ValueError(message)


def case_blocks(scope,stage):
    blocks=[]
    if stage=='pilot':
        for seed in scope['development_seeds']:
            for regime in REGIMES:
                blocks.append(('pilot',seed,'complementary',regime,2,True,STRONG,0,'generative'))
        return blocks
    require(stage=='evaluation','unknown study stage')
    for controller,repeats in [('generative',3),('conventional',1)]:
        for seed in scope['primary_seeds']:
            for regime in REGIMES:
                for rep in range(repeats):blocks.append(('primary',seed,'complementary',regime,2,True,ARMS,rep,controller))
        for seed in scope['broad_seeds']:
            for regime in ('host_failure','partition'):
                blocks.append(('broad',seed,'broad',regime,2,True,STRONG,0,controller))
        for seed in scope['primary_seeds']:
            for rep in range(2 if controller=='generative' else 1):
                blocks.append(('nonbinding',seed,'complementary','host_failure',6,True,('exact_fractional','evidence_sets'),rep,controller))
        for seed in scope['primary_seeds'][:12]:
            blocks.append(('no_sharing',seed,'complementary','host_failure',2,False,('evidence_sets',),0,controller))
    return blocks


def inputs(scope,stage):
    worlds={};policies={}
    for phase,seed,family,regime,cap,sharing,arms,rep,controller in case_blocks(scope,stage):
        w=scenario(seed,family,regime,cap,sharing,loss=scope['world']['loss'])
        w['world_sha256']=digest(w['world']);worlds[w['id']]=w
        key=f'{controller}-b{cap}'
        if key not in policies:
            genome=policy_genome(cap)
            policies[key]={'method':'FIXED_LLM' if controller=='generative' else 'CLASSICAL',
                           'policy_seed':0,'genome':genome,'genome_sha256':digest(genome),
                           'construction':'Common manually specified relay-upload protocol; no training or evolutionary selection.'}
    return {'schema':'gprme.resilience_worlds.v1','worlds':worlds},policies


def matrix(config):
    scope=checked(config['protocol']);blocks=case_blocks(scope,config['stage'])
    rng=random.Random(scope['order_seed']+(config['stage']=='evaluation'));rng.shuffle(blocks)
    positions={};orders={};rows=[]
    for block,values in enumerate(blocks):
        phase,seed,family,regime,cap,sharing,arms,rep,controller=values
        group=(controller,arms)
        if group not in orders:
            order=list(arms);rng.shuffle(order);orders[group]=order;positions[group]=0
        order=orders[group];shift=positions[group]%len(order);positions[group]+=1
        wid=scenario(seed,family,regime,cap,sharing,loss=scope['world']['loss'])['id']
        key=f'{controller}-b{cap}';policy=config['policies'][key]
        for position,arm in enumerate(order[shift:]+order[:shift]):
            generation_seed=1800000000+seed*10+rep*2048
            job=JobSpec(policy['method'],'VALIDATION',f'{phase}|{wid}|{arm}|{controller}',rep,0,
                        generation_seed,'cpu_reference_v1','measured_single_decision' if controller=='generative' else 'conventional_reference',
                        policy['genome_sha256'],'BOUND_AT_FREEZE',config['worker_contract']['execution']['model_revision'],
                        config['worker_contract']['execution']['tokenizer_revision'],config['source_commit'])
            rows.append({'phase':phase,'world_id':wid,'world_seed':seed,'condition':arm,'controller':controller,
                         'policy_key':key,'block_index':block,'position_in_block':position,'generation_repeat':rep,'job':asdict(job)})
    require(len({digest(r['job']) for r in rows})==len(rows),'duplicate experiment identity')
    return {'schema':'gprme.resilience_matrix.v1','rows':rows,'world_registry_sha256':digest(config['world_registry'])}


def validate_freeze(config,freeze,rows):
    require(freeze['status']=='FROZEN' and freeze['schema']=='gprme.resilience_freeze.v1','unfrozen study')
    require(freeze['protocol_hash']==digest({k:v for k,v in freeze.items() if k!='protocol_hash'}),'freeze hash mismatch')
    require(freeze['configuration_sha256']==digest(config) and freeze['matrix_sha256']==digest(rows),'frozen input changed')
    require(matrix(config)==rows,'matrix differs from prospective rule')
    for policy in config['policies'].values():require(policy['genome_sha256']==digest(policy['genome']),'policy changed')


class ResilienceWorker(ValidationWorker):
    def _backend(self,policy,spec):
        if self.fixture or policy['method']!='CLASSICAL':return super()._backend(policy,spec)
        from transformers import AutoTokenizer
        from .prompting import RuntimePromptCounter
        from .native_evaluation import ConventionalBackend
        if not hasattr(self,'_shared_tokenizer'):
            self._shared_tokenizer=AutoTokenizer.from_pretrained(self.model_path,local_files_only=True,
                                      revision=self.execution['tokenizer_revision'])
        counter=RuntimePromptCounter(self._shared_tokenizer,policy['genome'],self.execution['tokenizer_revision'])
        return ConventionalBackend(forwarding_plan,'CLASSICAL',counter,policy['genome'])

    def execute_resilience(self,row,spec,attempt,directory,policy,world):
        def build(wrapped,raw,out):
            return EvidenceResilienceEngine(world_from_scenario(world),wrapped,scenario_record=world,
                memory_arm=row['condition'],genome=policy['genome'],wall_clock=raw.generative,
                journal=out/'ledger.jsonl',context_token_counter=raw.context_token_counter)
        metrics,costs=self._run(row,spec,attempt,directory,policy,build)
        require(metrics['status'] in ('completed','policy_failed'),'unresolved failure cannot be scored')
        require(metrics['decision_requests']<=1 and metrics['model_requests']<=1,'single-decision budget violated')
        metrics.update(study='evidence_resilience_v1',controller=row['controller'],memory_arm=row['condition'],
                       original_confirmatory=False,
                       timing_scope='Measured causal model availability; fast no-request prefix and permanently settled tail. Conventional controller uses reference ticks and actual CPU accounting.')
        write_new(Path(directory)/'metrics.json',metrics)
        return {'metrics':metrics,'row':row,'policy_sha256':digest(policy),'world_record_sha256':digest(world),
                'directory':str(directory),'artifacts':artifacts(directory)},costs

"""Prospective complete-matrix finalist validation; no implicit launch or seeds.

World realizations, trained policies, training-ranked finalists and scientific
prerequisites must already be registered. This module never manufactures them.
"""
from copy import deepcopy
from dataclasses import asdict
import fcntl
import math
from pathlib import Path
import shutil
from statistics import fmean
from fractions import Fraction
from .aggregate import checked,reference,sha,read,costs,runtime_source
from .banks import ScenarioBank
from .jobs import JobSpec,JobStore
from .orchestration import once
from .schema import canonical,digest,compile_genome
from .search import Search

METHODS=('FULL','ORDINARY_QD','SCALAR_EVOLUTION','FIXED_LLM','MAPPO','CLASSICAL')
SEARCHED=METHODS[:3]
GENERATIVE=METHODS[:4]
SCHEMA='gprme.final_validation.v1'


def need(condition,message):
    if not condition:raise ValueError(message)


def canonical_world(world):
    # JSON-normalize tuple/list types; preserve every actual world parameter.
    import json
    return json.loads(canonical(asdict(world)))


def validate_realizations(config,*,fixture=False):
    """An explicit seed changes exogenous keys, never the registered block."""
    bank_doc=checked(config['common_bank']);bank=ScenarioBank(config['common_bank']['path'])
    registration=checked(config.get('world_realizations'))
    need(registration.get('schema')=='gprme.validation_realizations.v1' and
         registration.get('status')=='prospective_before_validation_outcomes','prospective nested environmental realization manifest required')
    need(registration.get('common_bank')==config['common_bank'],'realizations use a different common bank')
    need(registration.get('rule')=='fixed_registered_block_distinct_exogenous_seed_v1','explicit nested-world construction required')
    registered=bank_doc['suites']['VALIDATION'];blocks=registration['blocks']
    need(list(blocks)==[r['id'] for r in registered],'unchanged complete VALIDATION bank order required')
    need(registration['realization_ids']==[0,1],'exactly two environmental realizations required')
    if not fixture:need(len(blocks)==12,'unchanged12 validation blocks required')
    from .world import development_world
    from .native_evaluation import world_from_record
    if not fixture:
        from .validation_realizations import derive_seed
        design=checked(config['world_realization_design']);audit=checked(config['world_realization_audit'])
        need(registration['design_sha256']==digest(design) and design['common_bank']==config['common_bank'],'realization declaration differs')
        need(audit['status']=='passed_source_bound_environment_registry' and audit['registry_file']==config['world_realizations'] and audit['declaration']==config['world_realization_design'],'audited registry binding differs')
        need(audit['actual_model_requests']==audit['policy_episodes']==0 and audit['paired_blocks']==12,'realization audit scope differs')
        need(registration['construction_source']==design['construction_source'],'construction source declaration differs')
        sources=checked(registration['construction_source'])
        need({n:v['sha256'] for n,v in sources['files'].items()}==sources['source_sha256'],'complete immutable construction inventory differs')
        for entry in sources['files'].values():
            need(Path(entry['path']).is_file() and sha(entry['path'])==entry['sha256'],'immutable construction source changed')
        for name in ('validation_realizations.py','world.py','engine.py','network.py','schema.py','native_evaluation.py'):
            need(sources['source_sha256'][name]==sha(Path(__file__).with_name(name)),'environmental generator/RNG semantics changed since registry')
    seen_seeds=set();seen_scenarios=set();worlds={}
    for original in registered:
        block=blocks[original['id']]
        need(block['bank_record']==original,'base validation block changed')
        base=block['base_world']
        if not fixture:
            need(base==canonical_world(development_world(original['seed'],original['bodies'],original['regime'],original['horizon'])),
                 'registered layout/tasks/fault schedule changed')
        need(block['block_sha256']==digest({'bank_record':original,'base_world':base}),'block provenance hash')
        need(set(block['realizations'])=={'0','1'},'both explicit nested realizations required')
        for realization in (0,1):
            row=block['realizations'][str(realization)];world=row['world'];seed=row['world_seed']
            if not fixture:
                derived=derive_seed(config['common_bank']['sha256'],original['id'],realization)
                need(all(row[k]==v for k,v in derived.items()),'environmental key differs from declared domain-separated derivation')
            need(type(seed) is int and seed>=0 and seed==world['seed'],'explicit exogenous world seed required')
            expected=deepcopy(base);expected['seed']=seed
            need(world==expected,'nested realization changed layout/tasks/fault schedule instead of exogenous keys only')
            need(row['scenario_sha256']==digest(world),'nested scenario checksum')
            need(seed not in seen_seeds and row['scenario_sha256'] not in seen_scenarios,'reused environmental realization')
            seen_seeds.add(seed);seen_scenarios.add(row['scenario_sha256'])
            world_from_record({'world':world}) # Constructor only, no policy/physics execution.
            worlds[original['id'],realization]=row
    excluded={r['seed'] for rows in bank_doc['suites'].values() for r in rows}
    need(not seen_seeds&excluded,'validation exogenous keys overlap training/tuning bank')
    return registration,worlds


def verify_prerequisites(config):
    expected={'search_pairing','search_completion','scalar_lambda','classical_tuning','fixed_llm_tuning','mappo_training','runtime','timing','resources'}
    need(set(config['prerequisites'])==expected,'complete measured/design prerequisite set required')
    for name,item in config['prerequisites'].items():
        receipt=checked(item['receipt']);need(item.get('requirements'),'prerequisite criteria absent: '+name)
        for condition in item['requirements']:
            actual=receipt
            for part in condition['path']:actual=actual[part]
            need(actual==condition['equals'],'prerequisite criterion failed: '+name)
    from .panel_assignment import load_assignment
    ref=config['replicate_factors']['panel_assignment']
    need(config['prerequisites']['search_pairing']['receipt']==ref,'pairing prerequisite must bind the actual sealed assignment')
    pairing=load_assignment(ref)
    need(pairing['bank']==config['common_bank'],'registered assignment uses another common bank')
    value=checked(config['prerequisites']['scalar_lambda']['receipt'])
    need(config.get('scalar_lambda_receipt_path'),'explicit scalar selection value path required')
    for part in config['scalar_lambda_receipt_path']:value=value[part]
    need(type(value) in (int,float) and math.isfinite(value) and value>=0 and value==config['scalar_lambda'],'scalar lambda differs from measured selection receipt')
    need(config.get('upstream_cost_receipts'),'complete upstream cost ledger references required')
    for ref in config['upstream_cost_receipts']:checked(ref)



def validate_cohorts(config,*,fixture=False):
    manifest=checked(config['finalist_manifest'])
    need(manifest.get('status')=='registered_before_validation_outcomes','finalists must be fixed before validation')
    need(manifest.get('evidence_class')==('synthetic_selection_fixture' if fixture else 'actual_training_and_tuning'),'finalist provenance lane')
    need(set(manifest['methods'])==set(METHODS),'all six method cohorts required')
    policies={};groups={}
    for method in METHODS:
        definition=manifest['methods'][method];seeds=definition['policy_seed_order']
        need(seeds and len(set(seeds))==len(seeds) and all(type(s) is int and s>=0 for s in seeds),'distinct registered cohort seeds')
        kind='deterministic' if method=='CLASSICAL' else 'generation_replicate' if method=='FIXED_LLM' else 'trained_policy'
        need(definition['seed_kind']==kind,'training/generation/deterministic seed distinction')
        need(seeds==[0] if method=='CLASSICAL' else fixture or len(seeds)==5,'registered policy multiplicity')
        need(set(definition['groups'])=={str(s) for s in seeds},'all registered seed groups required')
        for seed in seeds:
            group=definition['groups'][str(seed)];candidates=group['candidates']
            need(0<len(candidates)<=4 if method in SEARCHED else len(candidates)==1,'bounded training-ranked finalists or one frozen comparator required')
            need(len({p['genome_sha256'] for p in candidates})==len(candidates),'duplicate finalist genomes')
            for p in candidates:
                need(p['method']==method and p['policy_seed']==seed,'policy cohort identity')
                need(type(p.get('generation_seed')) is int and p['generation_seed']>=0,'explicit prospective downstream deployment seed required')
                need(compile_genome(p['genome'])==p['genome'] and digest(p['genome'])==p['genome_sha256'],'candidate genome checksum')
                key=(method,seed,p['genome_sha256']);need(key not in policies,'duplicate policy');policies[key]=p
            groups[method,seed]=candidates
            if fixture:continue
            provenance=group['provenance']
            if method in SEARCHED:
                checkpoint=checked(provenance['checkpoint']);identity=checked(provenance['search_identity'])
                physical=checked(provenance['physical_costs']);audit=checked(provenance['audit'])
                need(checkpoint['identity_sha256']==digest(identity),'training checkpoint identity')
                search=Search.from_state(checkpoint['search'])
                from .panel_assignment import validate_search_identity
                need(identity['method']==method and identity['bank']==config['common_bank'],'training method/bank differs')
                validate_search_identity(identity,checked(identity['panel_configuration']),identity['operator_contract'])
                if method=='SCALAR_EVOLUTION':need(search.scalar_lambda==identity['scalar_lambda']==config['scalar_lambda'],'trained scalar objective differs from frozen lambda')
                need(search.method==method and identity['policy_seed']==seed and search.pending is None,'completed matching search required')
                need(len(search.history)==identity['proposal_limit'] and identity['proposal_limit']>=64 and not physical['unknown'],'full declared search budget and known cost required')
                need(identity.get('panel_assignment')==config['replicate_factors']['panel_assignment'],'search lacks registered dependence resolution')
                need(audit.get('status')=='closed_search_independently_audited' and audit.get('checkpoint')==provenance['checkpoint'],'closed independent search audit required')
                expected=search.finalists(4)
                need([p['genome'] for p in candidates]==[c.genome for c in expected],'finalists differ from top training quality/cost/hash order')
            elif method=='FIXED_LLM':
                tuned=checked(provenance['selection']);need(tuned['status']=='complete_development_tuning' and tuned['validation_accessed'] is False,'completed ordinary-only fixed tuning required')
                need(tuned['completed_episodes']==144 and tuned['selected_genome_sha256']==candidates[0]['genome_sha256'],'fixed prompt differs from complete tuning winner')
            elif method=='CLASSICAL':
                tuned=checked(provenance['audit']);need(tuned['status']=='passed' and tuned['episodes']==288,'complete common48 conventional tuning required')
                need(tuned['selected']['config']==candidates[0]['classical_config'],'classical configuration changed')
            else:
                p=candidates[0];meta=checked(p['checkpoint_metadata']);training=checked(p['training_bundle'])
                need(sha(p['checkpoint']['path'])==p['checkpoint']['sha256']==meta['sha256'],'MAPPO checkpoint checksum')
                need(meta['contract']==p['training_contract'] and meta['contract']['seed']==seed,'MAPPO trained seed/contract')
                need(meta['contract']['target_joint_transitions']>=2000000 and meta['progress']['joint_transitions']>=meta['contract']['target_joint_transitions'] and meta['pending_decisions']==0,'MAPPO full training/update boundary required')
                need(p['training_bundle']['sha256']==meta['contract']['common_bundle_manifest_sha256'] and training['source_digest']==meta['contract']['source_digest'],'MAPPO training source bundle')
                need(p['deployment_mappo_sha256']==sha(Path(__file__).with_name('mappo.py'))==training['source_sha256']['mappo.py'],'MAPPO training/deployment actor representation differs')
                need(checked(p['training_genome'])==p['genome'] and p['training_genome']['sha256']==meta['contract']['genome_sha256'],'MAPPO trained retrieval/genome changed')
    fixed=manifest['methods']['FIXED_LLM']
    need(len({g['candidates'][0]['genome_sha256'] for g in fixed['groups'].values()})==1,'fixed LLM seeds must share one tuned genome')
    return manifest,policies,groups


def validate_design(config,*,fixture=False):
    need(config.get('schema')==SCHEMA and config.get('status')=='prospectively_declared','complete prospective validation declaration required')
    need(config.get('evidence_class')==('synthetic_selection_fixture' if fixture else 'actual_development_selection'),'validation evidence lane')
    need(config['automatic_retry'] is False and config['confirmatory'] is False,'validation-only/no automatic retries required')
    need(config['selection_rule']=={'completion':'equal_mean_all12_blocks_both_realizations',
        'tie_cost':'mean_ordinary_validation_deployment_gpu_seconds_all_attempts','final_tie':'canonical_genome_sha256',
        'fresh_probe_scores_used_for_selection':False,'fresh_probe_costs_used_for_selection':False},'registered finalist selection rule changed')
    if not fixture:verify_prerequisites(config)
    bank,worlds=validate_realizations(config,fixture=fixture);manifest,policies,groups=validate_cohorts(config,fixture=fixture)
    need(set(config['runtime'])==set(METHODS),'all actual method runtime contracts required')
    for method,contract in config['runtime'].items():
        expected={'engine','timing_mode','model_revision','tokenizer_revision','source_commit'}
        need(set(contract['job_contract'])==expected,'exact JobSpec runtime fields required')
        declared_source=runtime_source(contract['runtime_source'],contract['job_contract']['source_commit'])
        if not fixture:
            actual_sources=config['worker_contract']['source_sha256']
            need({k:v['sha256'] for k,v in declared_source['files'].items()}==actual_sources,'JobSpec source receipt differs from actual worker inventory')
            for key in ('model_revision','tokenizer_revision'):
                need(contract['job_contract'][key]==config['worker_contract']['execution'][key],'JobSpec transport revision differs from actual worker')
            need(contract['job_contract']['engine']=='cpu_reference_v1','validation uses reference engine')
            need(contract['job_contract']['timing_mode']==('measured_wall_clock' if method in GENERATIVE else 'reference'),'actual declared method timing required')
    if not fixture:
        validate_prospective_factors(config,manifest)
        from .selection_streams import validate_stream_assignment
        validate_stream_assignment(config,manifest)
    protocol=checked(config['protocol']);ph=protocol.get('protocol_hash',digest(protocol));rows=[]
    need(config['realization_ids']==[0,1],'registered nested realization IDs')
    for block in bank['blocks']:
        for realization in (0,1):
            for method in METHODS:
                for seed in manifest['methods'][method]['policy_seed_order']:
                    generation=config['generation_seed_map'][method][str(seed)][block][str(realization)]
                    need(type(generation) is int and generation>=0,'explicit deployment generation/action seed required')
                    if method=='CLASSICAL':need(generation==0,'deterministic comparator has no invented stochastic seed')
                    for p in groups[method,seed]:
                        c=config['runtime'][method]['job_contract']
                        spec=JobSpec(method,'VALIDATION',block,realization,seed,generation,c['engine'],c['timing_mode'],p['genome_sha256'],ph,c['model_revision'],c['tokenizer_revision'],c['source_commit'])
                        rows.append({'job':asdict(spec),'policy_key':[method,seed,p['genome_sha256']],'world_key':[block,realization]})
    need(len({JobSpec(**r['job']).key for r in rows})==len(rows),'duplicate validation JobSpec')
    stress=[b for b,v in bank['blocks'].items() if v['bank_record']['regime'] in ('partition','host','mixed')]
    need(config['headline_comparator_stress_blocks']==stress,'headline stress subset must be predeclared from same bank')
    if not fixture:need(len(stress)==9,'exact existing9 stress blocks required')
    return bank,manifest,policies,groups,rows


def validate_probe_registry(config,worlds,*,fixture=False):
    registry=checked(config['fresh_probe_registry'])
    need(registry.get('status')=='registered_before_validation_outcomes' and registry.get('selection_use')=='diagnostic_only',
         'fresh probes must be prospective and diagnostic only')
    need(registry.get('world_realizations')==config['world_realizations'],'fresh probes use another scenario bank')
    probes=registry['probes'];need(len(probes)==8 and len({p['id'] for p in probes})==8,'exactly8 fresh probe definitions required')
    from .probes import ProbeSpec
    from .schema import Task
    ids=set()
    for p in probes:
        key=(p['source_block'],p['realization']);need(key in worlds,'fresh probe source is not registered validation realization')
        spec=ProbeSpec(p['id'],p['snapshot_time'],tuple(Task(**t) for t in p['tasks']),p['cut_x'])
        need(spec.snapshot_time+30<=worlds[key]['world']['horizon'],'fresh probe exceeds registered parent horizon')
        ordinary={t['id'] for t in worlds[key]['world']['tasks']}
        names={t.id for t in spec.tasks};need(not ordinary&names and not ids&names,'probe task IDs collide with ordinary/other probe tasks');ids|=names
    if not fixture:
        need(registry.get('freshness_provenance'),'new probe construction/exclusion provenance required')
        for entry in registry['freshness_provenance']:checked(entry)
    return registry


def row_identity(config,bank,row):
    spec=JobSpec(**row['job']);world=bank['blocks'][spec.block]['realizations'][str(spec.realization)]
    return {'job_key':spec.key,'runtime_source_sha256':config['runtime'][spec.method]['runtime_source']['sha256'],
        'block_sha256':bank['blocks'][spec.block]['block_sha256'],'realization':spec.realization,
        'world_seed':world['world_seed'],'scenario_sha256':world['scenario_sha256']}


class ValidationAttemptError(RuntimeError):
    def __init__(self,message,costs_value,classification,unknown=()):
        super().__init__(message);self.costs=costs_value;self.classification=classification;self.unknown=list(unknown)


class ValidationCoordinator:
    """Exact ordinary matrix with sealed-only resume and diagnostic-only probes."""
    def __init__(self,root,config,worker,*,fixture=False):
        self.root=Path(root);self.config=deepcopy(config);self.fixture=fixture
        self.bank,self.manifest,self.policies,self.groups,self.rows=validate_design(config,fixture=fixture)
        self.worlds={(b,r):v['realizations'][str(r)] for b,v in self.bank['blocks'].items() for r in (0,1)}
        self.probes=validate_probe_registry(config,self.worlds,fixture=fixture)
        self.worker=worker
        need(worker.snapshot_contract()==config['worker_contract'],'actual executor differs from declared source/runtime')
        self.root.mkdir(parents=True,exist_ok=True);self.store=JobStore(self.root/'jobs')
        once(self.root/'identity.json',config)
        self.stop_requested=False
        if not fixture:
            for key in ('gpu_admission_seconds','episode_reservation_seconds'):
                need(type(config[key]) in (int,float) and math.isfinite(config[key]) and config[key]>0,'declared finite resource admission cap')
            need(config['minimum_free_bytes']>=20*1024**3,'declared20GiB storage guard required')
            require_calls=sum(JobSpec(**row['job']).method in GENERATIVE for row in self.rows)*96
            allocation=checked(config['request_reserve'])
            item=next((r for r in allocation['allocations'] if r['id']==config['allocation_id']),None)
            need(item is not None and item['requests']>=require_calls,'whole ordinary matrix lacks request reserve')
            need(config['fresh_probe_allocation_id']!=config['allocation_id'],'fresh-probe cost allocation must remain separate')
            probe_allocation=next((r for r in allocation['allocations'] if r['id']==config['fresh_probe_allocation_id']),None)
            require_probes=sum(len(v) for (m,_),v in self.groups.items() if m in SEARCHED)*8*96
            need(probe_allocation is not None and probe_allocation['requests']>=require_probes,'fresh diagnostics lack separate full request reserve')
            for key in ('probe_reservation_seconds','probe_gpu_admission_seconds'):
                need(type(config[key]) in (int,float) and math.isfinite(config[key]) and config[key]>0,'positive fresh-probe admission budget required')

    def completed(self,row):
        spec=JobSpec(**row['job']);job=self.store.root/spec.key
        need((job/'complete.json').is_file(),'unsealed validation job; no automatic replay')
        result=self.store.result(spec)
        need(read(job/'spec.json')==asdict(spec),'sealed job identity changed')
        metrics=result['metrics'];need(result['outcome'] in ('completed','policy_failure'),'only terminal policy outcomes may select')
        if not self.fixture:
            need(metrics['evidence_class']==('live_development' if spec.method in GENERATIVE else 'non_generative_development'),'synthetic execution cannot select actual policies')
            need(metrics['method']==spec.method and metrics['world_seed']==self.worlds[spec.block,spec.realization]['world_seed'],'actual method/environment differs')
        need((result['outcome']=='policy_failure')==(metrics['status']=='policy_failed')==bool(result['policy_failure']),'terminal policy classification differs')
        need(metrics['analysis_provenance']==row_identity(self.config,self.bank,row),'exact nested scenario/source provenance differs')
        need(metrics['validation_design_sha256']==digest(self.config),'validation scientific configuration differs')
        expected_policy=self.policies[tuple(row['policy_key'])]
        need(metrics['policy_sha256']==digest(expected_policy),'actual selected policy/checkpoint differs')
        directory=Path(metrics['episode_directory']);need(directory==self.root/'episodes'/spec.key/result['attempt'],'episode artifact owner differs')
        need(metrics['validation_artifacts'] and {'metrics.json','settlement.json','declaration.json'}<=set(metrics['validation_artifacts']),'complete ordinary artifact seal required')
        for name,value in metrics['validation_artifacts'].items():
            path=(directory/name).resolve();need(directory.resolve() in path.parents,'artifact escapes attempt')
            need(path.is_file() and sha(path)==value['sha256'] and path.stat().st_size==value['bytes'],'sealed validation artifact changed')
        saved=read(directory/'metrics.json')
        need(saved=={k:v for k,v in metrics.items() if k not in ('validation_artifacts','episode_directory')},'raw metrics differ from result')
        need(read(directory/'settlement.json')['costs']==result['costs'],'raw physical settlement differs')
        events=[read_line for read_line in _json_lines(job/'attempts.jsonl')]
        need([r['event'] for r in events]==['started','completed'] and all(r['attempt']==result['attempt'] for r in events),'only one actual attempt; retries require a new prospective revision')
        need(events[-1]['costs']==result['costs'],'attempt/result costs differ');costs(result['costs'])
        need(metrics['weighted_denominator']>0 and math.isclose(metrics['completion'],metrics['weighted_numerator']/metrics['weighted_denominator'],rel_tol=0,abs_tol=1e-12),'weighted completion arithmetic')
        need(len(metrics['valid_latencies_seconds'])==metrics['valid_tasks'],'raw valid-report latency list required')
        need(metrics['model_requests']==result['costs']['requests'],'physical model request accounting differs')
        return result

    def physical_costs(self):
        totals={k:0 for k in ('gpu_seconds','requests','input_tokens','output_tokens','cpu_seconds','wall_seconds','gpu_energy_joules')};unknown=[];failed=[];missing={k:0 for k in totals}
        for row in self.rows:
            spec=JobSpec(**row['job']);job=self.store.root/spec.key
            if not job.exists():continue
            events=_json_lines(job/'attempts.jsonl');settled={};started=[]
            for event in events:
                if event['event']=='started':started.append(event['attempt'])
                elif 'costs' in event:
                    need(event['attempt'] not in settled,'duplicate physical attempt charge');costs(event['costs']);settled[event['attempt']]=event['costs']
                    if event['event']!='completed':failed.append({'job_key':spec.key,'attempt':event['attempt'],'classification':event['event']})
            if (job/'result.json').exists():
                value=read(job/'result.json');costs(value['costs'])
                need(value['attempt'] not in settled or settled[value['attempt']]==value['costs'],'conflicting physical cost');settled[value['attempt']]=value['costs']
            for a in started:
                if a not in settled:
                    partial=self.root/'episodes'/spec.key/a/'settlement.json'
                    if partial.is_file():
                        value=read(partial)['costs'];costs(value);settled[a]=value
                        unknown.append({'job_key':spec.key,'attempt':a,'reason':'physical settlement exists but terminal JobStore seal is absent'})
            for value in settled.values():
                for key in totals:
                    if key in value:totals[key]+=value[key]
                    else:missing[key]+=1
            unknown.extend({'job_key':spec.key,'attempt':a} for a in started if a not in settled)
        return {'observed_costs':totals,'missing_cost_attempts':missing,'unknown':unknown,'failed_attempts':failed,
                'scope':'ordinary validation physical attempts only; training/tuning and fresh probes are separate receipts'}

    def run(self,*,resume_sealed=False):
        with (self.root/'coordinator.lock').open('a+b') as lock:
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            started=self.root/'started.json'
            if started.exists():need(resume_sealed,'existing run needs explicit sealed-only resume')
            else:once(started,{'identity_sha256':digest(self.config)})
            for row in self.rows:
                spec=JobSpec(**row['job']);job=self.store.root/spec.key
                if (job/'complete.json').exists():
                    need(resume_sealed,'existing sealed job needs explicit resume');self.completed(row);continue
                need(not job.exists(),'unsealed or failed job blocks automatic resubmission')
                physical=self.physical_costs();need(not physical['unknown'] and not physical['failed_attempts'],'unsettled/failed work blocks continuation')
                reserve=self.config['episode_reservation_seconds'] if spec.method in GENERATIVE else 0.
                if self.stop_requested or (not self.fixture and (shutil.disk_usage(self.root).free<self.config['minimum_free_bytes'] or physical['observed_costs']['gpu_seconds']+reserve>self.config['gpu_admission_seconds'])):
                    return {'status':'admission_stopped_no_selection','physical_costs':physical,'selection':None}
                need(self.worker.snapshot_contract()==self.config['worker_contract'],'executor identity changed')
                attempt=self.store.begin(spec);directory=self.root/'episodes'/spec.key/attempt
                try:
                    metrics,allocation=self.worker.execute(row,spec,attempt,directory,
                        self.policies[tuple(row['policy_key'])],self.worlds[tuple(row['world_key'])],
                        row_identity(self.config,self.bank,row),self.probes)
                    costs(allocation)
                    need(metrics['analysis_provenance']==row_identity(self.config,self.bank,row),'worker returned another world/source')
                    need(metrics['status'] in ('completed','policy_failed'),'failed execution cannot be selected')
                    self.store.finish(spec,attempt,metrics,allocation,policy_failure={'policy_errors':metrics.get('policy_errors',[])} if metrics['status']=='policy_failed' else None)
                except ValidationAttemptError as error:
                    if error.classification=='infrastructure_failed':self.store.infrastructure_failure(spec,attempt,str(error),error.costs)
                    else:self.store.execution_failure(spec,attempt,str(error),error.costs,classification=error.classification)
                    raise
                except BaseException:
                    # An unexpected adapter/programming failure cannot manufacture
                    # a cost receipt. Its started attempt remains unknown and
                    # blocks every resume until explicitly reconciled.
                    raise
                finally:
                    from .jobs import _atomic
                    _atomic(self.root/'physical_costs.json',self.physical_costs())
                self.completed(row)
            result={'status':'ordinary_validation_complete_awaiting_fresh_probe_diagnostics','configuration_sha256':digest(self.config),
                'jobs':{JobSpec(**r['job']).key:str(self.store.root/JobSpec(**r['job']).key) for r in self.rows},
                'physical_costs':self.physical_costs(),'selection':None}
            once(self.root/'ordinary_complete.json',result);return result


def _json_lines(path):
    import json
    return [json.loads(line) for line in Path(path).read_text().splitlines()] if Path(path).exists() else []


def diagnostic_rows(coordinator):
    """All eight fresh forks for every training-ranked searched finalist."""
    rows=[]
    for key,policy in coordinator.policies.items():
        if key[0] not in SEARCHED:continue
        for probe in coordinator.probes['probes']:
            parent=next(r for r in coordinator.rows if tuple(r['policy_key'])==key and
                        r['world_key']==[probe['source_block'],probe['realization']])
            spec=JobSpec(**parent['job']);record=asdict(spec)
            record['block']='fresh-probe::'+probe['id']+'::'+spec.block
            rows.append({'job':record,'policy_key':list(key),'probe':probe,'parent_row':parent})
    return rows


def verified_diagnostic(coordinator,row):
    store=JobStore(coordinator.root/'diagnostic_jobs');spec=JobSpec(**row['job']);directory=store.root/spec.key
    need((directory/'complete.json').is_file(),'all eight diagnostic probes must be sealed before selected freeze')
    result=store.result(spec);payload=result['metrics']
    need(read(directory/'spec.json')==row['job'] and result['outcome'] in ('completed','policy_failure'),'fresh-probe identity/outcome')
    need(payload['kind']=='fresh_validation_probe' and payload['validation_design_sha256']==digest(coordinator.config),'fresh-probe declaration differs')
    need(payload['probe_registry']==coordinator.config['fresh_probe_registry'] and payload['probe']==row['probe'],'fresh-probe definition differs')
    need(payload['policy_sha256']==digest(coordinator.policies[tuple(row['policy_key'])]),'fresh-probe policy differs')
    parent=coordinator.completed(row['parent_row']);parent_spec=JobSpec(**row['parent_row']['job'])
    expected=coordinator.root/'episodes'/parent_spec.key/parent['attempt']
    need(payload['parent_result']==reference(coordinator.store.root/parent_spec.key/'result.json'),'fresh-probe parent seal differs')
    snapshot=expected/'snapshots'/('time-'+str(row['probe']['snapshot_time'])+'.json')
    need(payload['parent_snapshot']==reference(snapshot),'fresh-probe snapshot differs')
    out=coordinator.root/'diagnostics'/spec.key/result['attempt']
    need(payload['directory']==str(out),'fresh-probe artifact owner differs')
    from .fixed_llm_tuning import verify_artifacts
    need({'metrics.json','settlement.json','declaration.json','inference_journal.jsonl'}<=set(payload['artifacts']),'fresh-probe evidence missing')
    verify_artifacts(out,payload['artifacts'])
    metrics=read(out/'metrics.json');need(metrics==payload['metrics'],'fresh-probe retained metrics differ')
    need(metrics['status'] in ('completed','policy_failed') and (result['outcome']=='policy_failure')==(metrics['status']=='policy_failed')==bool(result['policy_failure']),'fresh-probe policy outcome classification')
    need(read(out/'settlement.json')['costs']==result['costs'],'fresh-probe physical allocation differs')
    events=_json_lines(directory/'attempts.jsonl')
    need([r['event'] for r in events]==['started','completed'] and all(r['attempt']==result['attempt'] for r in events),'fresh-probe retries are not registered')
    need(events[-1]['costs']==result['costs'],'fresh-probe attempt cost differs')
    need(metrics['model_requests']==result['costs']['requests'],'fresh-probe owned HTTP count differs')
    costs(result['costs']);return result


def run_diagnostics(coordinator,*,resume_sealed=False):
    """Explicit second stage; ordinary results are immutable before any forks."""
    c=coordinator
    # Never rank a partial ordinary matrix or choose which finalists get probes.
    need((c.root/'ordinary_complete.json').is_file(),'whole ordinary matrix must close before diagnostics')
    for row in c.rows:c.completed(row)
    store=JobStore(c.root/'diagnostic_jobs')
    with (c.root/'coordinator.lock').open('a+b') as lock:
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        for row in diagnostic_rows(c):
            spec=JobSpec(**row['job']);job=store.root/spec.key
            if (job/'complete.json').exists():
                need(resume_sealed,'existing diagnostic requires explicit sealed-only resume');verified_diagnostic(c,row);continue
            need(not job.exists(),'unsealed diagnostic blocks resubmission')
            if c.stop_requested or (not c.fixture and shutil.disk_usage(c.root).free<c.config['minimum_free_bytes']):
                return {'status':'diagnostic_admission_stopped_no_selection','selection':None}
            if not c.fixture:
                total=sum(store.cost_totals(JobSpec(**r['job'])).get('gpu_seconds',0) for r in diagnostic_rows(c) if (store.root/JobSpec(**r['job']).key).exists())
                need(total+c.config['probe_reservation_seconds']<=c.config['probe_gpu_admission_seconds'],'fresh-probe admission cap; no selection on partial diagnostics')
            need(c.worker.snapshot_contract()==c.config['worker_contract'],'diagnostic executor identity changed')
            parent=c.completed(row['parent_row']);parent_spec=JobSpec(**row['parent_row']['job'])
            parent_directory=c.root/'episodes'/parent_spec.key/parent['attempt']
            attempt=store.begin(spec);out=c.root/'diagnostics'/spec.key/attempt
            try:
                payload,allocation=c.worker.execute_probe(row,spec,attempt,out,c.policies[tuple(row['policy_key'])],parent_directory,
                    reference(c.store.root/parent_spec.key/'result.json'))
                store.finish(spec,attempt,payload,allocation,policy_failure={'policy_errors':payload['metrics'].get('policy_errors',[])} if payload['metrics']['status']=='policy_failed' else None)
            except ValidationAttemptError as error:
                if error.classification=='infrastructure_failed':store.infrastructure_failure(spec,attempt,str(error),error.costs)
                else:store.execution_failure(spec,attempt,str(error),error.costs,classification=error.classification)
                raise
            verified_diagnostic(c,row)
    return {'status':'all_registered_fresh_diagnostics_complete','probes':len(diagnostic_rows(c)),'selection':None}


def finalize_selection(coordinator):
    """Reread every seal; publish no winner before the exact matrix closes."""
    c=coordinator;ordinary={JobSpec(**r['job']).key:c.completed(r) for r in c.rows}
    diagnostics=[verified_diagnostic(c,r) for r in diagnostic_rows(c)]
    physical=c.physical_costs();need(not physical['unknown'] and not physical['failed_attempts'],'unknown or failed physical work prevents final freeze')
    summaries={};selected={};receipts=[]
    for (method,seed),candidates in c.groups.items():
        values=[]
        for policy in candidates:
            rows=[r for r in c.rows if r['policy_key']==[method,seed,policy['genome_sha256']]]
            need(len(rows)==len(c.bank['blocks'])*2,'complete per-finalist ordinary matrix')
            keys=[JobSpec(**r['job']).key for r in rows];results=[ordinary[k] for k in keys]
            # Every cost in this mean is an ordinary deployment attempt. This
            # revision permits no retries; future retries need a new declaration.
            exact=exact_completion_mean([v['metrics'] for v in results])
            values.append({'genome_sha256':policy['genome_sha256'],'completion':float(exact),
                'completion_exact':{'numerator':exact.numerator,'denominator':exact.denominator},
                'mean_ordinary_gpu_seconds':fmean(c.store.cost_totals(JobSpec(**r['job']))['gpu_seconds'] for r in rows),
                'ordinary_job_keys':keys,'ordinary_episodes':len(keys)})
        best=min(values,key=lambda r:(-Fraction(r['completion_exact']['numerator'],r['completion_exact']['denominator']),r['mean_ordinary_gpu_seconds'],r['genome_sha256']))
        chosen=deepcopy(next(p for p in candidates if p['genome_sha256']==best['genome_sha256']))
        key=method+':'+str(seed);summaries[key]=values;selected[method,seed]=deepcopy(chosen)
        receipt={'schema':'gprme.finalist_selection.v1','status':'selected_frozen','selection_split':'VALIDATION',
            'evidence_class':'synthetic_selection_fixture' if c.fixture else 'actual_development_selection',
            'method':method,'policy_seed':seed,'seed_kind':c.manifest['methods'][method]['seed_kind'],
            'selected_genome_sha256':chosen['genome_sha256'],'selected_policy_sha256':digest(chosen),'selected_policy':deepcopy(chosen),'configuration_sha256':digest(c.config),
            'ordinary_rule':c.config['selection_rule'],'candidate_summaries':values,'selected_summary':best,
            'ordinary_jobs':{k:{'result':reference(c.store.root/k/'result.json'),'complete':reference(c.store.root/k/'complete.json')} for v in values for k in v['ordinary_job_keys']},
            'fresh_diagnostics':[{'job_key':v['job_key'],'result':reference(c.root/'diagnostic_jobs'/v['job_key']/'result.json'),'costs':v['costs']} for v in diagnostics if v['metrics']['policy_key'][:2]==[method,seed]],
            'probe_scores_used_for_selection':False,'probe_costs_used_for_tie':False}
        if method in SEARCHED and not c.fixture:
            receipt['search_identity']=c.manifest['methods'][method]['groups'][str(seed)]['provenance']['search_identity']
        path=c.root/'selection'/('policy-'+method+'-'+str(seed)+'.json');path.parent.mkdir(exist_ok=True);once(path,receipt)
        chosen['selection_evidence']=reference(path);receipts.append(chosen)
    # Aggregate only the selected comparator cohort on the predeclared stress
    # subset. FULL finalist selection is already fixed, but is not a comparator.
    from .aggregate import analysis_sources,selection_receipt
    methods={m:{'policy_seeds':c.manifest['methods'][m]['policy_seed_order'],'deterministic':m=='CLASSICAL',
                'genomes':{str(s):selected[m,s]['genome_sha256'] for s in c.manifest['methods'][m]['policy_seed_order']},
                'deployment_policy_sha256':{str(s):digest(selected[m,s]) for s in c.manifest['methods'][m]['policy_seed_order']},
                'runtime_contract':c.config['runtime'][m]['job_contract'],'runtime_source':c.config['runtime'][m]['runtime_source']} for m in METHODS[1:]}
    chosen_rows=[r for r in c.rows if r['job']['method'] in methods and r['job']['block'] in c.config['headline_comparator_stress_blocks'] and
                 r['job']['genome_hash']==selected[r['job']['method'],r['job']['policy_seed']]['genome_sha256']]
    blocks={b:{'regime':c.bank['blocks'][b]['bank_record']['regime'],'block_sha256':c.bank['blocks'][b]['block_sha256'],
               'realizations':{str(r):{k:c.worlds[b,r][k] for k in ('world_seed','scenario_sha256')} for r in (0,1)}} for b in c.config['headline_comparator_stress_blocks']}
    matrix={'schema':'gprme.analysis_matrix.v1','stage':'validation_selection','methods':methods,
            'suites':{'VALIDATION':{'blocks':blocks,'realizations':[0,1]}},'jobs':[r['job'] for r in chosen_rows]}
    if not c.fixture:
        factors=deepcopy(c.config['replicate_factors']);factors['methods']={m:factors['methods'][m] for m in METHODS[1:]}
        for m in SEARCHED[1:]:
            factors['methods'][m]['selection_receipts']={str(p['policy_seed']):p['selection_evidence'] for p in receipts if p['method']==m}
        matrix['replicate_factors']=factors
    folder=c.root/'selection';once(folder/'comparator_matrix.json',matrix)
    once(folder/'comparator_index.json',{'schema':'gprme.analysis_index.v1','job_directories':{JobSpec(**r['job']).key:str(c.store.root/JobSpec(**r['job']).key) for r in chosen_rows}})
    need(c.config['analysis_source_sha256']==analysis_sources(),'selection analysis source changed')
    plan={'schema':'gprme.registered_analysis.v1','status':'prospective','evidence_class':'synthetic_analysis_fixture' if c.fixture else 'registered_analysis',
          'stage':'validation_selection','analysis_source_sha256':c.config['analysis_source_sha256'],'launcher_sha256':c.config['launcher_sha256'],
          'bootstrap':c.config['bootstrap'],'quantile_rule':'R_type7','infrastructure_retry':{'maximum_attempts':1,'rule':'explicit_infrastructure_only_all_attempt_costs'},
          'endpoint_definitions':{},'protocol':c.config['protocol'],'matrix':reference(folder/'comparator_matrix.json')}
    once(folder/'comparator_analysis.json',plan)
    comparator=selection_receipt(folder/'comparator_analysis.json',folder/'comparator_index.json',fixture=c.fixture)
    once(folder/'comparator_selection.json',comparator)
    result={'schema':'gprme.selected_methods.v1','status':'frozen_selected_methods','selection_split':'VALIDATION',
        'evidence_class':'synthetic_selection_fixture' if c.fixture else 'actual_development_selection',
        'configuration_sha256':digest(c.config),'policies':receipts,
        'registered_policy_seed_order':{m:c.manifest['methods'][m]['policy_seed_order'] for m in METHODS},
        'headline_comparators':comparator['selected'],'conventional_comparator':comparator['selected']['H3'],
        'comparator_selection':reference(folder/'comparator_selection.json'),
        'ordinary_physical_costs':physical,'fresh_probe_physical_costs':{k:sum(v['costs'][k] for v in diagnostics) for k in ('gpu_seconds','requests','input_tokens','output_tokens','cpu_seconds','wall_seconds')},
        'fresh_probe_gpu_energy':{'observed_joules':sum(v['costs'].get('gpu_energy_joules',0) for v in diagnostics),'missing_attempts':sum('gpu_energy_joules' not in v['costs'] for v in diagnostics)},
        'training_and_tuning_costs':c.config.get('upstream_cost_receipts',[]),'scope':'finalist12x2 selection; separate selected-cohort9-stress headline comparison; no confirmatory outcomes'}
    once(folder/'selected_methods.json',result);return result


def validate_prospective_factors(config,manifest):
    """Check shared-factor design before outcomes; no future receipt hashes."""
    from .panel_assignment import load_assignment
    factors=config['replicate_factors']
    need(set(factors)=={'schema','conditioning','panel_assignment','methods'} and factors['schema']=='gprme.replicate_factors.v2','prospective replicate-factor schema')
    need(factors['conditioning']=='fixed_train_and_validation_banks' and set(factors['methods'])==set(METHODS),'complete fixed-bank factor declaration')
    assignment=load_assignment(factors['panel_assignment'])
    for method in METHODS:
        row=factors['methods'][method];seeds=manifest['methods'][method]['policy_seed_order']
        if method in SEARCHED:
            levels={p:v['policy_seed'] for p,v in assignment['panels'].items()}
            need(set(row)=={'factor_id','levels','search_identities'} and row['factor_id']=='search_panel_draw' and row['levels']==levels,'searched factor must bind actual panel draws without invented future selection receipts')
            need(set(seeds)==set(levels.values()) and set(row['search_identities'])=={str(v) for v in seeds},'complete searched factor levels')
            for seed in seeds:need(row['search_identities'][str(seed)]==manifest['methods'][method]['groups'][str(seed)]['provenance']['search_identity'],'factor/training lineage differs')
        else:
            expected={'factor_id':('deterministic:' if method=='CLASSICAL' else 'independent:')+method,
                      'levels':{'configuration':0} if method=='CLASSICAL' else {'seed:'+str(seed):seed for seed in seeds}}
            need(row==expected,'nonsearched seed types cannot gain implied panel matching')


def exact_completion_mean(metrics):
    """Preserve mathematical ties in integer-weight task completion ratios."""
    need(bool(metrics),'nonempty exact completion matrix required')
    fractions=[]
    for row in metrics:
        numerator,denominator=row['weighted_numerator'],row['weighted_denominator']
        need(all(type(v) in (int,float) and math.isfinite(v) and int(v)==v for v in (numerator,denominator)),
             'integer raw task-weight sums required for exact finalist rank')
        need(0<=numerator<=denominator and denominator>0,'valid raw completion ratio')
        fractions.append(Fraction(int(numerator),int(denominator)))
    return sum(fractions,Fraction())/len(fractions)

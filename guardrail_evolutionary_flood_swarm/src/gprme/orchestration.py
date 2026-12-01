"""Explicit, fail-closed orchestration; importing this module launches no work."""
from __future__ import annotations
from copy import deepcopy
from dataclasses import asdict
import fcntl
import hashlib
import json
import math
from pathlib import Path
from .jobs import _atomic, JobStore
from .schema import canonical, compile_runtime_genome
from .search import Search,Evaluation,EpisodeScore,ProbeScore,pilot_edges,canonical_hash
from .mutation import audit_mutation_journal
from .mutation_policy import TrainingFeedbackStore

class NeedsInspection(RuntimeError):pass

def read(path):return json.loads(Path(path).read_text())
def checksum(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(condition,message):
    if not condition:raise NeedsInspection(message)
def rows(path):return [json.loads(x) for x in Path(path).read_text().splitlines()] if Path(path).exists() else []
def once(path,value):
    path=Path(path)
    if path.exists():require(read(path)==value,'immutable orchestration record differs: '+str(path));return
    path.parent.mkdir(parents=True,exist_ok=True)
    # Atomic publication follows an exclusive per-run coordinator lock.
    _atomic(path,value)
def reference(path):return {'path':str(Path(path).resolve()),'sha256':checksum(path)}
def checked(reference_value):
    require(set(reference_value)=={'path','sha256'},'exact artifact reference required')
    path=Path(reference_value['path']);require(path.is_file() and checksum(path)==reference_value['sha256'],'referenced artifact changed/missing')
    return read(path)
def tuple_state(value):return tuple(tuple_state(v) for v in value) if isinstance(value,(tuple,list)) else value

def validate_readiness(declaration,source_hashes):
    """Check declared receipts, never manufacture readiness from defaults."""
    require(declaration.get('status')=='prospectively_declared','execution not prospectively declared')
    require(declaration['bank']['sha256']==declaration['bank_sha256'],'actual bank reference differs from readiness identity')
    require(declaration.get('budget_semantics')=='pre_candidate_admission_cap_one_candidate_overrun','explicit admission-cap/overrun accounting required')
    ready=checked(declaration['readiness'])
    require(ready.get('source_sha256')==source_hashes,'readiness/source mismatch')
    for key in ('operator_revision','runtime_contract_revision','timing_mode','bank_sha256'):
        require(ready.get(key)==declaration.get(key),'readiness contract mismatch '+key)
    require(declaration['timing_mode'] in ('measured_wall_clock','calibrated'),'unsupported timing lane; no silent fallback')
    if declaration['timing_mode']=='calibrated':
        scope=declaration['scoped_timing']
        validation=checked(scope['validation']);plan=checked(scope['selected_method_wall_clock_plan'])
        require(validation.get('scope')==scope['scope'],'timing receipt does not cover declared scope')
        require(validation.get('screen_passed') is True,'measured kernel alone is not timing validation')
        require(validation.get('kernel_sha256')==scope['kernel_sha256'],'timing kernel differs from scoped validation')
        require(plan.get('status')=='prospectively_declared' and declaration['method'] in plan.get('methods',[]),'selected-method wall-clock plan missing')
        require(plan.get('bank_sha256')==declaration['bank_sha256'],'wall-clock follow-up bank differs')
    require(set(ready.get('checks',{}))>={'runtime','timing','resources'},'measured readiness receipts missing')
    for name,check in ready['checks'].items():
        value=checked(check['receipt']);requirements=check.get('requirements',[])
        require(requirements,'readiness receipt has no declared observable checks: '+name)
        for condition in requirements:
            actual=value
            for key in condition['path']:actual=actual[key]
            require(actual==condition['equals'],'readiness receipt criterion failed: '+name)
    for key in ('gpu_budget_seconds','candidate_reservation_seconds'):
        require(type(declaration.get(key)) in (int,float) and math.isfinite(declaration[key]) and declaration[key]>0,'finite declared resource budget required')
    require(declaration['candidate_reservation_seconds']<=declaration['gpu_budget_seconds'],'candidate reservation exceeds entire budget')
    require(type(declaration.get('minimum_free_bytes')) is int and declaration['minimum_free_bytes']>0,'declared storage reserve required')
    return ready

def sealed_evaluation(job,candidate,expected_spec=None):
    """Read only an explicitly completed job; never call begin() to seal it."""
    job=Path(job);candidate=Path(candidate)
    require((job/'complete.json').exists(),'evaluation unsealed; no automatic panel retry')
    spec=read(job/'spec.json');marker=read(job/'complete.json');result=read(job/'result.json')
    require(canonical_hash(spec)==job.name==marker['job_key']==result['job_key'],'evaluation job identity')
    require(marker['result_sha256']==checksum(job/'result.json'),'evaluation completion checksum')
    require(result.get('outcome') in ('completed','policy_failure'),'unrecognized evaluation terminal outcome')
    require((result['outcome']=='policy_failure')==bool(result.get('policy_failure')),'evaluation terminal classification differs')
    if expected_spec is not None:require(spec==asdict(expected_spec),'evaluation specification changed')
    declared=read(candidate/'candidate.json');metrics=read(candidate/'evaluation.json')
    require(declared['job']==spec and declared['attempt']==result['attempt'] and metrics==result['metrics'],'candidate/job receipt mismatch')
    require(canonical_hash(declared['genome'])==spec['genome_hash'],'evaluation genome binding')
    for name,artifact in metrics['artifacts'].items():
        path=(candidate/name).resolve();require(candidate.resolve() in path.parents,'artifact escapes candidate')
        require(checksum(path)==artifact['sha256'] and path.stat().st_size==artifact['bytes'],'evaluation artifact changed')
    return Evaluation(tuple(EpisodeScore(**v) for v in metrics['episodes']),tuple(ProbeScore(**v) for v in metrics['probes'])),result

def evaluation_costs(evaluator,index,genome):
    """Bill each attempt once, including unsealed failed attempts with receipts."""
    spec=evaluator.specification(genome,index);job=evaluator.store.root/spec.key;candidate=evaluator.root/f'candidate-{index}-{spec.key[:12]}'
    billed={};unknown=[]
    for event in rows(job/'attempts.jsonl'):
        if 'costs' in event:
            require(event['attempt'] not in billed,'duplicate physical attempt charge');JobStore._validate_costs(event['costs']);billed[event['attempt']]=event['costs']
    for filename in ('result.json',):
        if (job/filename).exists():
            result=read(job/filename);JobStore._validate_costs(result['costs'])
            require(result['attempt'] not in billed or billed[result['attempt']]==result['costs'],'conflicting attempt cost receipts');billed[result['attempt']]=result['costs']
    if (candidate/'failure.json').exists():
        failure=read(candidate/'failure.json');JobStore._validate_costs(failure['costs'])
        require(failure['attempt'] not in billed or billed[failure['attempt']]==failure['costs'],'conflicting failure cost receipts');billed[failure['attempt']]=failure['costs']
    partial={}
    declaration=read(candidate/'candidate.json') if (candidate/'candidate.json').exists() else None
    for path in candidate.rglob('settlement.json') if candidate.exists() else []:
        settlement=read(path)
        if declaration is not None and declaration['attempt'] not in billed:
            JobStore._validate_costs(settlement['costs']);partial[str(path.relative_to(candidate))]=settlement['costs']
        unknown.extend({'stage':str(path.parent),'request_id':rid} for rid in settlement['unknown_usage_request_ids'])
    started={event['attempt'] for event in rows(job/'attempts.jsonl') if event['event']=='started'}
    unknown.extend({'job':spec.key,'attempt':attempt,'reason':'unsettled physical attempt cost'} for attempt in sorted(started-set(billed)))
    if job.exists() and not billed and not started:unknown.append({'job':spec.key,'reason':'unsettled physical attempt cost'})
    totals={key:sum(cost.get(key,0) for cost in list(billed.values())+list(partial.values())) for key in ('gpu_seconds','requests','input_tokens','output_tokens')}
    return {'job_key':spec.key,'attempts':billed,'partial_stage_costs':partial,'observed_costs':totals,'unknown':unknown}

class SealedPanelRunner:
    def __init__(self,evaluator):self.evaluator=evaluator
    def paths(self,index,genome):
        e=self.evaluator;spec=e.specification(genome,index)
        return spec,e.store.root/spec.key,e.root/f'candidate-{index}-{spec.key[:12]}'
    def __call__(self,index,genome,panel):
        e=self.evaluator;spec,job,candidate=self.paths(index,genome)
        if job.exists():return sealed_evaluation(job,candidate,spec)[0]
        e.index=index
        e(deepcopy(genome),dict(panel))
        return sealed_evaluation(job,candidate,spec)[0]
    def register_feedback(self,index,genome,store):
        digest=canonical_hash(genome)
        if digest in {v['parent_sha256'] for v in store.state_dict()['registrations']}:return
        spec,job,candidate=self.paths(index,genome);sealed_evaluation(job,candidate,spec);store.register(candidate,job)

class SearchCoordinator:
    """One proposal transaction per checkpoint; resumes only sealed work.

    mutation_factory(journal_dir,feedback) must return real ModelMutation in production.
    meter_factory(path) must return verified UUID GPUTelemetry in production.
    Test fixtures must remain explicitly labelled outside this executor.
    """
    def __init__(self,root,identity,evaluator,mutation_factory,meter_factory,compiler,
                 *,operator_contract,source_hashes):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.identity=deepcopy(identity);validate_readiness(identity,source_hashes)
        once(self.root/'identity.json',identity)
        self.panels=SealedPanelRunner(evaluator);self.mutation_factory=mutation_factory;self.meter_factory=meter_factory;self.compiler=compiler
        self.operator_contract=deepcopy(operator_contract);once(self.root/'operator_contract.json',operator_contract)
        require(evaluator.job_suite=='TRAIN','Search requires TRAIN job namespace')
        require(evaluator.policy_seed==identity['policy_seed'] and evaluator.source_commit==identity['source_commit'],'evaluator source/policy seed differs')
        edge_artifact=checked(identity['empirical_edges'])
        require(('compact_protocol' in identity)==(edge_artifact.get('schema')=='gprme.compact_fixed_edges.v1'),'original and compact edge protocols cannot be mixed')
        if 'compact_protocol' in identity:require(edge_artifact['compact_protocol']==identity['compact_protocol'],'compact edge scope differs')
        self.edges=validate_edge_artifact(edge_artifact)
        from .compact_scope import validate_search_identity
        assignment=validate_search_identity(identity,evaluator.config,operator_contract)
        validate_panel_bank(evaluator.config,identity['bank'],suite='TRAIN',policy_seed=evaluator.policy_seed,registered_panel=assignment['panel'])
        require(evaluator.timing_mode==identity['timing_mode'] and evaluator.method==identity['method'],'evaluator timing/method differs from readiness')
        require(canonical_hash(evaluator.config)==identity['panel_configuration_sha256'],'evaluator panel differs from readiness')
        require(evaluator.config.get('execution_contract')==identity['execution_contract'],'actual backend execution contract not bound')
        if identity['timing_mode']=='calibrated':require(identity['execution_contract']['kernel_sha256']==identity['scoped_timing']['kernel_sha256'],'execution kernel differs from validated timing receipt')
    def save(self,search,feedback,status):
        state={'schema':1,'identity_sha256':canonical_hash(self.identity),'search':search.state_dict(),'feedback':feedback.state_dict(),'status':status}
        directory=self.root/'checkpoints';directory.mkdir(exist_ok=True);number=len(list(directory.glob('*.json')));path=directory/f'{number:06d}.json'
        once(path,state);_atomic(self.root/'HEAD.json',reference(path));return state
    def restore(self):
        state=checked(read(self.root/'HEAD.json'));require(state['identity_sha256']==canonical_hash(self.identity),'checkpoint identity changed')
        return Search.from_state(state['search']),TrainingFeedbackStore.from_state(state['feedback'])
    def physical_costs(self):
        totals={'gpu_seconds':0.,'requests':0,'input_tokens':0,'output_tokens':0};unknown=[]
        for tx in sorted((self.root/'proposals').glob('*')) if (self.root/'proposals').exists() else []:
            if (tx/'mutation_meter.json').exists():
                meter=read(tx/'mutation_meter.json');totals['gpu_seconds']+=meter['allocated_gpu_seconds']
                if (tx/'mutation_journal').exists():
                    try:audit=audit_mutation_journal(tx/'mutation_journal')
                    except (FileNotFoundError,ValueError):audit={'status':'requires_inspection'}
                    totals['requests']+=audit.get('http_dispatch_intents',0);totals['input_tokens']+=audit.get('prompt_tokens_observed',0);totals['output_tokens']+=audit.get('completion_tokens_observed',0)
                    if audit['status']!='settled':unknown.append({'proposal':tx.name,'reason':'mutation dispatch or usage unsealed'})
            elif (tx/'intent.json').exists():unknown.append({'proposal':tx.name,'reason':'mutation allocation unsealed'})
            if (tx/'evaluation_intent.json').exists():
                entry=read(tx/'evaluation_intent.json');cost=evaluation_costs(self.panels.evaluator,entry['index'],entry['genome'])
                for key in totals:totals[key]+=cost['observed_costs'][key]
                unknown.extend(cost['unknown'])
        return {'observed_costs':totals,'unknown':unknown,'scope':'each mutation stage and each evaluation attempt once; prior shared qualification cost reported separately'}
    def _budget(self):
        import shutil
        require(shutil.disk_usage(self.root).free>=self.identity.get('minimum_free_bytes',0),'storage reserve blocks new candidate admission')
        costs=self.physical_costs();require(not costs['unknown'],'unknown physical work blocks another proposal')
        return costs['observed_costs']['gpu_seconds']+self.identity['candidate_reservation_seconds']<=self.identity['gpu_budget_seconds']
    def _proposal(self,parent,index,rng,before_hash,feedback):
        tx=self.root/'proposals'/f'{index:06d}';intent={'index':index,'parent':parent,'parent_sha256':canonical_hash(parent),'search_before_sha256':before_hash,'rng_before':json.loads(json.dumps(rng.getstate()))}
        existed=tx.exists();tx.mkdir(parents=True,exist_ok=True);once(tx/'intent.json',intent)
        receipt=tx/'proposal.json'
        if not receipt.exists() and existed:
            # A fully settled WAL plus allocation can recover a lost wrapper
            # receipt, but never a failed/unknown call or an unsealed meter.
            require((tx/'mutation_meter.json').exists() and (tx/'mutation_journal').exists(),'unsealed mutation; explicit inspection required')
            audit=audit_mutation_journal(tx/'mutation_journal');records=rows(tx/'mutation_journal/terminal.jsonl')
            require(audit['status']=='settled' and len(records)==1,'mutation response not uniquely sealed')
            record=records[0];require(record['status']=='completed','failed mutation is not automatically repaired')
            require(record['mutation_contract']['parent_sha256']==canonical_hash(parent),'recovered mutation parent changed')
            raw=record['raw_completion']
            if record['finish_reason']!='stop' or record['prompt_tokens']>3072 or record['completion_tokens']>1024:
                raw={'invalid_mutation':'truncated or token-budget violation','request_id':record['request_id']}
            # Current ModelMutation consumes no RNG; require the recorded
            # before-state to avoid pretending to recover an unknown mutator.
            proposal={'raw':raw,'gpu_seconds':record['accounting']['gpu_seconds'],'request_id':record['request_id'],'metadata':record}
            self._seal_proposal(tx,proposal,rng.getstate(),'sealed_wal_recovery')
        elif not receipt.exists():
            meter=self.meter_factory(tx/'mutation_telemetry.jsonl');mutation=None;error=None;proposal=None
            try:
                meter.start();mutation=self.mutation_factory(tx/'mutation_journal',feedback)
                require(mutation.snapshot_contract()==self.operator_contract,'mutation backend/sampling differs')
                proposal=mutation(deepcopy(parent),index,rng)
            except BaseException as caught:error=caught
            finally:
                cleanup=[]
                if mutation is not None:
                    try:mutation.close()
                    except BaseException as caught:cleanup.append(caught)
                try:meter.stop();once(tx/'mutation_meter.json',meter.summary())
                except BaseException as caught:cleanup.append(caught)
                if cleanup:
                    once(tx/'cleanup_errors.json',[{'type':type(c).__name__,'message':str(c)} for c in cleanup])
                    if error is None:error=cleanup[0]
            if error is not None:raise error
            self._seal_proposal(tx,proposal,rng.getstate(),'live')
        saved=read(receipt)
        require(saved['terminal_sha256']==checksum(tx/'mutation_journal/terminal.jsonl') and saved['meter_sha256']==checksum(tx/'mutation_meter.json'),'sealed proposal artifacts changed')
        rng.setstate(tuple_state(saved['rng_after']));return deepcopy(saved['proposal'])
    def _seal_proposal(self,tx,proposal,rng_after,origin):
        proposal=deepcopy(proposal);request_cost=proposal['gpu_seconds'];proposal['gpu_seconds']=read(tx/'mutation_meter.json')['allocated_gpu_seconds'];proposal['request_interval_gpu_seconds']=request_cost
        once(tx/'proposal.json',{'proposal':proposal,'rng_after':json.loads(json.dumps(rng_after)),'origin':origin,'terminal_sha256':checksum(tx/'mutation_journal/terminal.jsonl'),'meter_sha256':checksum(tx/'mutation_meter.json')})
    def run(self,search,feedback,*,proposal_limit,seed_genome,explicit_resume=False):
        require(type(proposal_limit) is int and proposal_limit>=0,'proposal ceiling required')
        require(proposal_limit==self.identity['proposal_limit'],'proposal ceiling differs from frozen identity')
        require(canonical_hash(seed_genome)==self.identity['seed_genome_sha256'],'initial genome differs from frozen identity')
        require({key:list(value) for key,value in search.edges.items()}==self.edges,'Search edges differ from measured pilot artifact')
        with (self.root/'coordinator.lock').open('a+b') as lock:
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            if (self.root/'HEAD.json').exists():
                require(explicit_resume,'existing search needs explicit resume');search,feedback=self.restore()
            else:
                require(search.mutation_revision==self.identity['operator_revision'],'search operator differs from declaration')
                import random
                require(not search.history and search.pending is None and search.rng.getstate()==random.Random(self.identity.get('parent_selection_seed',self.identity['policy_seed'])).getstate(),'new Search must start from declared seed and empty history')
                require(search.mutation_backend_contract in (None,self.operator_contract),'search backend differs from declaration')
                search.mutation_backend_contract=deepcopy(self.operator_contract)
                self.save(search,feedback,'initialized')
            require(search.method==self.identity['method'] and search.panel==self.panels.evaluator.config['panel'],'restored Search method/panel differs')
            require(search.mutation_backend_contract==self.operator_contract,'restored mutation backend differs')
            while len(search.history)<proposal_limit or search.pending is not None:
                bind_evaluator(self.identity,self.panels.evaluator)
                if 'panel_assignment' in self.identity:
                    from .compact_scope import validate_search_identity
                    validate_search_identity(self.identity,self.panels.evaluator.config,self.operator_contract)
                cost=self.physical_costs();require(not cost['unknown'],'unknown physical work blocks another proposal')
                next_tx=self.root/'proposals'/f'{len(search.history):06d}'
                if search.pending is None and not next_tx.exists() and not self._budget():self.save(search,feedback,'budget_exhausted');break
                index=search.pending['history_index'] if search.pending is not None else len(search.history);before=canonical_hash(search.state_dict());tx=self.root/'proposals'/f'{index:06d}'
                def evaluate(genome,panel):
                    once(tx/'evaluation_intent.json',{'index':index,'genome':genome,'genome_sha256':canonical_hash(genome)})
                    value=self.panels(index,genome,panel);self.panels.register_feedback(index,genome,feedback);return value
                def propose(parent,i,rng):return self._proposal(parent if parent is not None else seed_genome,i,rng,before,feedback)
                propose.operator_revision=self.identity['operator_revision'];propose.snapshot_contract=lambda:deepcopy(self.operator_contract)
                try:
                    if search.pending is not None:
                        spec,job,candidate=self.panels.paths(index,search.pending['genome']);sealed_evaluation(job,candidate,spec)
                        search.retry_pending(evaluate)
                    else:search.run(propose,self.compiler,evaluate,1,seed_genome=seed_genome)
                except BaseException:
                    self.save(search,feedback,'requires_inspection');_atomic(self.root/'physical_costs.json',self.physical_costs());raise
                self.save(search,feedback,'checkpointed');_atomic(self.root/'physical_costs.json',self.physical_costs())
            return search,feedback


def derive_empirical_edges(records,bins=6):
    require(records,'empty descriptor pilot')
    # Repeated children retain their observations but are not independent genomes.
    edges={axis:list(pilot_edges([row['descriptors'][axis] for row in records],bins)) for axis in ('rho','recovery','switch')}
    return {'edges':edges,'bins':bins,'quantile':'R type7','observation_count':len(records),'distinct_genomes':len({row['genome_sha256'] for row in records}),
            'sampling_unit':'ordered proposal evaluations; repeated canonical genomes explicitly counted, not independent genome draws'}

def validate_edge_artifact(artifact):
    if artifact.get('schema')=='gprme.compact_fixed_edges.v1':
        from .compact_scope import fixed_edges
        return fixed_edges(artifact)
    require(artifact.get('status')=='measured_empirical_edges_frozen','measured pilot edges required before Search')
    expected=derive_empirical_edges(artifact['observations'],artifact['bins'])
    require(expected['edges']==artifact['edges'],'edge values differ from complete empirical observations')
    require(len(artifact['observations'])==artifact['declared_evaluations'],'incomplete or selected descriptor pilot')
    require(artifact.get('evidence_class')=='actual_model_evaluations','synthetic edge fixtures cannot launch Search')
    pilot=checked(artifact['pilot']);require(pilot.get('status')=='completed_actual_descriptor_pilot','pilot completion absent')
    require(artifact['observations']==pilot['observations'] and artifact['panel']==pilot['panel'],'edge artifact selected or changed pilot sample')
    for row in artifact['observations']:
        checked(row['job_complete']);checked(row['evaluation'])
        spec=read(Path(row['job_directory'])/'spec.json')
        require(spec['suite']=='PILOT' and spec['timing_mode'] in ('measured_wall_clock','calibrated'),'edge result is not a generative PILOT job')
        require(spec['genome_hash']==row['genome_sha256'],'edge genome differs from job')
        evaluation,_=sealed_evaluation(row['job_directory'],row['candidate_directory'])
        require_live_evaluation(row['candidate_directory'])
        require(evaluation.descriptors(artifact['panel'])==row['descriptors'],'edge observation not supported by sealed physical evaluation')
    return expected['edges']


def validate_panel_bank(panel_config,bank_reference,*,suite,policy_seed,common_bank_reference=None,registered_panel=None):
    from .banks import ScenarioBank
    checked(bank_reference);bank=ScenarioBank(bank_reference['path'])
    panel=panel_config['panel']
    require(set(panel)=={'healthy','partition','fault','mixed'},'balanced panel required')
    require(len(set(panel.values()))==4,'distinct panel worlds required')
    if suite=='TRAIN':require(panel==(registered_panel if registered_panel is not None else bank.training_panel(policy_seed)),'panel differs from registered common training panel/explicit assignment')
    elif suite!='PILOT':raise NeedsInspection('unsupported panel suite')
    for role,identifier in panel.items():
        actual_suite,row=bank.scenarios[identifier];configured=panel_config['worlds'][identifier]
        require(actual_suite==suite and row['regime']==('host' if role=='fault' else role),'panel regime or suite differs')
        require((row['seed'],row['regime'])==(configured['seed'],configured['regime']),'configured world differs from bank')
        require(row.get('bodies',8)==8 and row.get('horizon',180)==180,'only reference N8/180s panels supported')
        require(type(configured['generation_seed']) is int,'declared generation seed required')
    if suite=='PILOT':
        require(common_bank_reference is not None,'pilot must be checked against common development bank')
        checked(common_bank_reference);common=ScenarioBank(common_bank_reference['path'])
        require(not {bank.scenarios[v][1]['seed'] for v in panel.values()} & {row['seed'] for _,row in common.scenarios.values()},'pilot seed overlaps common train/validation/development bank')
    return bank


def qualified_proposals(audit_reference,operator_revision):
    """Verify the closed pilot and independently apply every eligible raw edit."""
    from .mutation_policy import assess_edit,family_for
    from .mutation_delta import apply_delta
    from .mutation_emitter import apply_target_delta,REVISION as TARGET_REVISION
    audit=checked(audit_reference);directory=Path(audit['directory']);result=read(directory/'result.json');manifest=read(directory/'manifest.json');cfg=read(directory/'configuration.json')
    require(audit.get('diversity_gate_passed') is True and result.get('diversity_gate_passed') is True,'closed mutation diversity gate failed or unaudited')
    for name,key in (('result.json','result_sha256'),('manifest.json','manifest_sha256'),('configuration.json','configuration_sha256')):
        require(checksum(directory/name)==audit[key],'closed mutation audit binding differs: '+name)
    require(cfg['operator_revision']==result['operator_revision']==operator_revision,'qualified mutation revision differs')
    require(cfg['gate']=={'per_family_calls':12,'minimum_valid_nonidentity_per_family':8,'minimum_unique_valid_children_per_family':4,'minimum_unique_typed_execution_signatures':4},'mutation gate was altered')
    for name,expected in result['artifact_sha256'].items():require(checksum(directory/name)==expected,'qualified mutation artifact changed')
    require(audit_mutation_journal(directory/'mutation_journal')['status']=='settled','qualified mutation WAL unsettled')
    parent=read(directory/'parent.json');proposals=rows(directory/'proposals.jsonl');selected=[];stats={family:[] for family in ('typed','text')}
    require(len(proposals)==24 and [r['index'] for r in proposals]==list(range(24)),'complete original proposal order required')
    for row in proposals:
        index=row['index'];raw=row['proposal']['raw'];family=family_for(index)
        try:
            child=(apply_target_delta(raw,parent,index,cfg['target_emitter']['seed']) if operator_revision==TARGET_REVISION else apply_delta(raw,parent,family))
            disposition=assess_edit(parent,child,family)
        except (ValueError,TypeError):disposition={'status':'invalid_delta'}
        require(disposition['status']==row['disposition']['status'],'closed raw proposal classification differs')
        if disposition['status']=='eligible':
            require(row['proposal']['metadata']['compiled_genome']==child,'qualified compiled child differs from raw edit')
            stats[family].append(disposition)
            selected.append({'proposal_index':index,'request_id':row['proposal']['request_id'],'genome':child,'genome_sha256':canonical_hash(child),'family':family})
    for family,values in stats.items():
        require(len(values)>=8 and len({v['child_sha256'] for v in values})>=4,'independently recomputed mutation gate failed')
        if family=='typed':require(len({v['executable_typed_sha256'] for v in values})>=4,'independently recomputed executable diversity failed')
    return selected,{'audit':audit_reference,'directory':str(directory),'prior_shared_gpu_seconds':result['allocated_gpu_seconds'],'prior_shared_requests':result['http_dispatch_intents'],'rule':'historical shared development cost, counted once outside new panel work'}


def bind_evaluator(declaration,evaluator):
    require(evaluator.source_commit==declaration['source_commit'] and evaluator.policy_seed==declaration['policy_seed'],'evaluator source/policy seed differs')
    require(evaluator.timing_mode==declaration['timing_mode'] and evaluator.method==declaration['method'],'evaluator differs from declared timing/method')
    require(canonical_hash(evaluator.config)==declaration['panel_configuration_sha256'],'evaluator configuration differs')
    require(evaluator.config.get('execution_contract')==declaration['execution_contract'],'evaluator backend contract not bound')
    if declaration['timing_mode']=='calibrated':require(declaration['execution_contract']['kernel_sha256']==declaration['scoped_timing']['kernel_sha256'],'actual kernel differs from validation')


class DescriptorPilotCoordinator:
    """All eligible proposals, in original order; no model proposal is reissued."""
    def __init__(self,root,declaration,evaluator,source_hashes):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.declaration=deepcopy(declaration)
        validate_readiness(declaration,source_hashes);bind_evaluator(declaration,evaluator)
        require(evaluator.job_suite=='PILOT','descriptor pilot needs explicit PILOT job namespace')
        validate_panel_bank(evaluator.config,declaration['bank'],suite='PILOT',policy_seed=evaluator.policy_seed,common_bank_reference=declaration['common_bank'])
        self.selected,self.prior=qualified_proposals(declaration['mutation_audit'],declaration['operator_revision'])
        require([row['proposal_index'] for row in self.selected]==declaration['eligible_proposal_indices'],'declared ordered eligible set differs; no selection or deduplication')
        self.panels=SealedPanelRunner(evaluator);once(self.root/'identity.json',declaration)
    def costs(self):
        entries=[evaluation_costs(self.panels.evaluator,row['proposal_index'],row['genome']) for row in self.selected]
        return {'observed_costs':{key:sum(e['observed_costs'][key] for e in entries) for key in ('gpu_seconds','requests','input_tokens','output_tokens')},'unknown':[v for e in entries for v in e['unknown']],'attempts':entries,'prior_shared_mutation_qualification':self.prior}
    def run(self,*,explicit_resume=False):
        with (self.root/'coordinator.lock').open('a+b') as lock:
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            marker=self.root/'started.json'
            if marker.exists():require(explicit_resume,'existing descriptor pilot needs explicit resume')
            else:once(marker,{'identity_sha256':canonical_hash(self.declaration)})
            observations=[]
            for row in self.selected:
                index=row['proposal_index'];spec,job,candidate=self.panels.paths(index,row['genome'])
                cost=self.costs();require(not cost['unknown'],'unknown evaluation work blocks pilot continuation')
                import shutil
                if not job.exists():require(shutil.disk_usage(self.root).free>=self.declaration['minimum_free_bytes'],'storage reserve blocks new pilot candidate')
                if not job.exists() and cost['observed_costs']['gpu_seconds']+self.declaration['candidate_reservation_seconds']>self.declaration['gpu_budget_seconds']:
                    once(self.root/'budget_stop.json',cost);return {'status':'budget_admission_stopped','costs':cost}
                try:
                    evaluation=self.panels(index,row['genome'],self.panels.evaluator.config['panel']);require_live_evaluation(candidate)
                finally:_atomic(self.root/'physical_costs.json',self.costs())
                observation={k:row[k] for k in ('proposal_index','request_id','genome_sha256','family')}
                terminal=read(job/'result.json');observation.update(outcome=terminal['outcome'],policy_failure=terminal['policy_failure'])
                observation.update(descriptors=evaluation.descriptors(self.panels.evaluator.config['panel']),job_directory=str(job.resolve()),candidate_directory=str(candidate.resolve()),job_complete=reference(job/'complete.json'),evaluation=reference(candidate/'evaluation.json'))
                once(self.root/f'observation-{index:03d}.json',observation);observations.append(observation)
            result={'status':'completed_actual_descriptor_pilot','evidence_class':'actual_model_evaluations','identity':self.declaration,'identity_sha256':canonical_hash(self.declaration),'panel':self.panels.evaluator.config['panel'],'observations':observations,'declared_evaluations':len(self.selected),'distinct_genomes':len({r['genome_sha256'] for r in self.selected}),'costs':self.costs(),'limits':'Repeated canonical children are charged repeated proposals, not independent genome draws.'}
            once(self.root/'result.json',result);return result


def freeze_edges(pilot_reference,output,bins=6):
    pilot=checked(pilot_reference)
    require(pilot.get('status')=='completed_actual_descriptor_pilot' and pilot.get('evidence_class')=='actual_model_evaluations','complete actual descriptor pilot required')
    require(not pilot['costs']['unknown'],'unknown physical work prevents edge freeze')
    require([v['proposal_index'] for v in pilot['observations']]==pilot['identity']['eligible_proposal_indices'],'incomplete or selected pilot observations')
    try:summary=derive_empirical_edges(pilot['observations'],bins)
    except ValueError as error:
        value={'status':'descriptor_edges_collapsed','pilot':pilot_reference,'error':str(error),'edges':None,'automatic_expansion_or_invented_edges':False};once(output,value);return value
    value={'status':'measured_empirical_edges_frozen','evidence_class':'actual_model_evaluations','pilot':pilot_reference,'observations':pilot['observations'],'declared_evaluations':pilot['declared_evaluations'],'panel':pilot['panel'],**summary}
    validate_edge_artifact(value);once(output,value);return value


def require_live_evaluation(candidate):
    candidate=Path(candidate)
    expected=[candidate/role/'metrics.json' for role in ('healthy','partition','fault','mixed')]
    expected += [candidate/role/f'probe-{cut}'/'metrics.json' for role in ('partition','mixed') for cut in (0,1)]
    for path in expected:
        metrics=read(path)['ordinary_metrics']
        require(metrics.get('evidence_class')=='live_development','synthetic/non-generative evaluation cannot supply empirical Search edges')
        require(metrics['status'] in ('completed','policy_failed'),'nonterminal live policy outcome')
    return True

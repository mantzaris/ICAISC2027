"""Prospective sealed-matrix analysis; no runner, test access, or protocol freeze.

Real confirmation requires an already frozen protocol. Synthetic fixtures use a
separate explicit lane and never produce confirmatory evidence. Physical/source
provenance is checked against registered receipts, not inferred from filenames.
"""
from dataclasses import asdict,fields
from fractions import Fraction
import hashlib,json,math
from pathlib import Path
from statistics import fmean
from .jobs import JobSpec
from .protocol import require_frozen
from .schema import canonical,digest
from .statistics import crossed_effect,conjunction,select_comparators,practical_metrics
from .search import quantile

SCHEMA='gprme.registered_analysis.v1'
METHODS=('FULL','ORDINARY_QD','SCALAR_EVOLUTION','FIXED_LLM','MAPPO','CLASSICAL')
COMPARATORS=METHODS[1:]
SOURCE_MODULES=('aggregate.py','statistics.py','search.py','jobs.py','protocol.py','schema.py','panel_assignment.py')
COST_KEYS=('gpu_seconds','requests','input_tokens','output_tokens')

def need(condition,message):
    if not condition:raise ValueError(message)

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def reference(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}
def checked(ref):
    need(isinstance(ref,dict) and set(ref)=={'path','sha256'},'exact path/checksum reference required')
    need(Path(ref['path']).is_file() and sha(ref['path'])==ref['sha256'],'artifact checksum mismatch: '+str(ref['path']))
    return read(ref['path'])
def hash_value(value):return isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value)
def number(value):return type(value) in (int,float) and math.isfinite(value)
def count(value):return type(value) is int and value>=0

def analysis_sources():
    package=Path(__file__).resolve().parent
    return {name:sha(package/name) for name in SOURCE_MODULES}

def costs(value):
    need(isinstance(value,dict) and set(COST_KEYS)<=set(value),'complete physical attempt costs required')
    need(all(number(v) and v>=0 for v in value.values()),'finite nonnegative physical costs required')
    need(all(count(value[k]) for k in COST_KEYS[1:]),'integer physical request/token counters required')
    return value

def runtime_source(ref,commit):
    doc=checked(ref)
    need(doc.get('source_commit')==commit and doc.get('files'),'runtime source identity missing')
    for name,item in doc['files'].items():
        need(name and isinstance(item,dict) and set(item)=={'path','sha256'},'runtime source file reference invalid')
        need(Path(item['path']).is_file() and sha(item['path'])==item['sha256'],'archived runtime source changed')
    return doc

def registration_contract(plan):
    """Non-circular analysis pin prepared before the frozen protocol/job hashes."""
    return digest({key:plan[key] for key in ('schema','analysis_source_sha256','launcher_sha256',
        'bootstrap','quantile_rule','infrastructure_retry','endpoint_definitions')})

def matrix_registration(matrix):
    """Pin all jobs before inserting their common, subsequently frozen hash."""
    body={key:value for key,value in matrix.items() if key!='jobs'}
    body['jobs']=[{key:value for key,value in job.items() if key!='protocol_hash'} for job in matrix['jobs']]
    return digest(body)

def verify_registration(plan,protocol,matrix):
    expected={'analysis_contract_sha256':registration_contract(plan),
              'run_matrix_registration_sha256':matrix_registration(matrix),
              'comparator_selection_sha256':plan['comparator_selection']['sha256'],
              'scenario_manifest_sha256':digest(matrix['suites'])}
    need(protocol.get('aggregate_analysis_registration')==expected,'frozen aggregate registration differs')
    need(protocol['analysis_sha256']==expected['analysis_contract_sha256'] and
         protocol['run_matrix_sha256']==expected['run_matrix_registration_sha256'],
         'top-level frozen analysis/matrix pins differ')

def _validate_plan(path,fixture):
    plan=read(path)
    need(plan.get('schema')==SCHEMA and plan.get('status')=='prospective','prospective analysis declaration required')
    need(plan.get('analysis_source_sha256')==analysis_sources(),'analysis source drift')
    expected='synthetic_analysis_fixture' if fixture else 'registered_analysis'
    need(plan.get('evidence_class')==expected,'synthetic/real analysis lane mismatch')
    need(plan.get('stage') in ('validation_selection','confirmatory'),'unknown analysis stage')
    need(plan.get('quantile_rule')=='R_type7','prospective type7 aggregation required')
    boot=plan['bootstrap']
    need(type(boot.get('resamples')) is int and boot['resamples']>0 and type(boot.get('seed')) is int,'registered bootstrap parameters required')
    protocol=checked(plan['protocol']);matrix=checked(plan['matrix'])
    need(matrix.get('schema')=='gprme.analysis_matrix.v1','analysis matrix schema')
    need(matrix.get('stage')==plan['stage'],'matrix stage mismatch')
    if not fixture:
        need(boot['resamples']==protocol['analysis']['bootstrap_resamples']==10000,'confirmatory bootstrap count differs')
        if plan['stage']=='confirmatory':
            require_frozen(protocol);verify_registration(plan,protocol,matrix)
    retry=plan['infrastructure_retry']
    need(set(retry)=={'maximum_attempts','rule'} and type(retry['maximum_attempts']) is int and retry['maximum_attempts']>=1,'declared retry ceiling required')
    need(retry['rule']=='explicit_infrastructure_only_all_attempt_costs','unknown retry rule')
    need(isinstance(plan.get('endpoint_definitions',{}),dict),'endpoint definitions must be explicit references')
    return plan,protocol,matrix

def validate_deployment_policies(definition,*,fixture=False):
    policies=definition.get('deployment_policy_sha256')
    if policies is None:
        need(fixture,'actual selected matrix requires complete deployment policy hashes')
        return None
    need(type(policies) is dict and set(policies)=={str(seed) for seed in definition['policy_seeds']} and all(hash_value(value) for value in policies.values()),'complete per-seed deployment policy hashes required')
    return policies

def validate_replicate_factors(matrix,*,fixture=False):
    """Bind actual selected searched cohorts to the one-shot shared panel draw."""
    factors=matrix.get('replicate_factors')
    if factors is None:
        need(fixture,'actual analysis requires explicit replicate-factor mapping')
        return None
    from .panel_assignment import load_assignment,validate_search_identity,METHODS as SEARCHED
    need(set(factors)=={'schema','conditioning','panel_assignment','methods'} and factors['schema']=='gprme.replicate_factors.v2','replicate-factor schema differs')
    need(factors['conditioning']=='fixed_train_and_validation_banks','replicate estimand conditioning differs')
    assignment=load_assignment(factors['panel_assignment'],fixture=fixture)
    need(assignment['conditioning']==factors['conditioning'],'assignment estimand differs')
    need(set(factors['methods'])==set(matrix['methods']),'replicate-factor method cohort differs')
    levels={panel_id:p['policy_seed'] for panel_id,p in assignment['panels'].items()}
    for method,definition in matrix['methods'].items():
        row=factors['methods'][method];seeds=definition['policy_seeds']
        policies=validate_deployment_policies(definition,fixture=fixture)
        if method in SEARCHED:
            need(set(row)=={'factor_id','levels','search_identities','selection_receipts'} and row['factor_id']=='search_panel_draw' and row['levels']==levels,'searched replicate levels must be the registered panel draws')
            need(set(row['levels'].values())==set(seeds),'searched policy cohort does not cover the panel draws')
            need(set(row['search_identities'])==set(row['selection_receipts'])=={str(seed) for seed in seeds},'complete searched cohort lineage required')
            for seed in seeds:
                identity_ref=row['search_identities'][str(seed)];identity=checked(identity_ref)
                need(identity['method']==method and identity['policy_seed']==seed and identity['panel_assignment']==factors['panel_assignment'],'search identity does not match replicate factor')
                panel=checked(identity['panel_configuration'])
                validate_search_identity(identity,panel,fixture=fixture)
                selected=checked(row['selection_receipts'][str(seed)])
                need(selected['status']=='selected_frozen' and selected['selection_split']=='VALIDATION' and selected['method']==method and selected['policy_seed']==seed,'selected-search lineage differs')
                need(selected['selected_genome_sha256']==definition['genomes'][str(seed)] and selected['search_identity']==identity_ref,'selected genome not bound to its actual searched replicate')
                if policies is not None:need(selected.get('selected_policy_sha256')==policies[str(seed)],'selected deployment policy not bound to actual searched replicate')
        else:
            wanted=({'configuration':seeds[0]} if method=='CLASSICAL' else {'seed:'+str(seed):seed for seed in seeds})
            factor_id=('deterministic:' if method=='CLASSICAL' else 'independent:')+method
            need(row=={'factor_id':factor_id,'levels':wanted},'nonsearched methods cannot gain implied panel/seed matching')
    return factors


def matched_policy_pairs(matrix,method,comparator):
    factors=matrix.get('replicate_factors')
    if factors is None:return None
    a,b=(factors['methods'][name] for name in (method,comparator))
    if a['factor_id']!='search_panel_draw' or b['factor_id']!='search_panel_draw':return None
    need(set(a['levels'])==set(b['levels']),'matched panel levels differ')
    return [(a['levels'][level],b['levels'][level]) for level in sorted(a['levels'])]


def compare_replicate_factors(matrix,selection_matrix):
    test,validation=matrix.get('replicate_factors'),selection_matrix.get('replicate_factors')
    if test is None and validation is None:return
    need(test is not None and validation is not None,'validation/test replicate-factor contract missing')
    need(all(test[key]==validation[key] for key in ('schema','conditioning','panel_assignment')),'validation/test panel or conditioning differs')
    for method in COMPARATORS:need(test['methods'][method]==validation['methods'][method],'validation/test replicate lineage differs')

def _matrix(plan,protocol,matrix,fixture):
    validation=plan['stage']=='validation_selection';methods=COMPARATORS if validation else METHODS
    need(set(matrix['methods'])==set(methods),'complete registered method set required')
    suites=matrix['suites']
    need(set(suites)=={'VALIDATION'} if validation else {'stress','composition','healthy'}<=set(suites)<= {'stress','composition','healthy','external'},'required suite set differs')
    protocol_hash=protocol.get('protocol_hash',digest(protocol))
    unique_worlds=set();unique_scenarios=set();unique_blocks=set()
    for suite,definition in suites.items():
        need(bool(definition['blocks']),'nonempty scenario blocks required')
        realizations=definition['realizations']
        need(isinstance(realizations,list) and realizations and all(count(r) for r in realizations) and len(set(realizations))==len(realizations),'distinct registered realizations required')
        if not fixture:
            need(len(realizations)==protocol['splits']['nested_realizations']==2,'nested realization count differs')
            if not validation:need(len(definition['blocks'])==protocol['splits']['test_blocks'][suite],'registered block count differs')
        for block,definition_block in definition['blocks'].items():
            need(isinstance(block,str) and block and hash_value(definition_block.get('block_sha256')),'independent block identity missing')
            need(definition_block['block_sha256'] not in unique_blocks,'duplicate independent block identity')
            unique_blocks.add(definition_block['block_sha256'])
            need(set(definition_block.get('realizations',{}))=={str(r) for r in realizations},'explicit scenario for every nested realization required')
            if validation:need(definition_block.get('regime') in ('partition','host','mixed'),'validation comparator selection requires declared stress blocks')
            for realization in realizations:
                world=definition_block['realizations'][str(realization)]
                need(count(world.get('world_seed')) and hash_value(world.get('scenario_sha256')),'realization-specific scenario provenance missing')
                need(world['world_seed'] not in unique_worlds and world['scenario_sha256'] not in unique_scenarios,'duplicate underlying world across nested realizations/blocks/suites')
                unique_worlds.add(world['world_seed']);unique_scenarios.add(world['scenario_sha256'])
    wanted={}
    runtime={}
    for method,definition in matrix['methods'].items():
        seeds=definition['policy_seeds']
        need(isinstance(seeds,list) and seeds and all(count(s) for s in seeds) and len(set(seeds))==len(seeds),'distinct registered policy seeds required')
        need(definition.get('deterministic') is (method=='CLASSICAL'),'deterministic cohort declaration differs')
        validate_deployment_policies(definition,fixture=fixture)
        if method=='CLASSICAL':need(len(seeds)==1,'deterministic baseline cannot gain invented policy replicates')
        if not fixture and method!='CLASSICAL':
            n=protocol['splits']['fixed_llm_generation_seeds' if method=='FIXED_LLM' else 'search_seeds']
            need(len(seeds)==n==5,'registered independent policy/generation cohort differs')
        need(set(definition['genomes'])=={str(s) for s in seeds} and all(hash_value(h) for h in definition['genomes'].values()),'selected genome cohort differs')
        contract=definition['runtime_contract']
        need(set(contract)=={'engine','timing_mode','model_revision','tokenizer_revision','source_commit'},'exact runtime contract required')
        need(all(isinstance(v,str) and v for v in contract.values()),'nonempty runtime contract fields required')
        runtime[method]=runtime_source(definition['runtime_source'],contract['source_commit'])
        for suite,definition_suite in suites.items():
            for block in definition_suite['blocks']:
                for seed in seeds:
                    for realization in definition_suite['realizations']:wanted[method,suite,block,seed,realization]=None
    jobs={}
    for item in matrix['jobs']:
        need(set(item)=={f.name for f in fields(JobSpec)},'JobSpec field set differs')
        spec=JobSpec(**item);key=(spec.method,spec.suite,spec.block,spec.policy_seed,spec.realization)
        need(key in wanted and wanted[key] is None,'duplicate or unexpected matrix job')
        definition=matrix['methods'][spec.method]
        need(count(spec.generation_seed),'registered generation seed required')
        need(spec.genome_hash==definition['genomes'][str(spec.policy_seed)],'job selected-genome mismatch')
        need(spec.protocol_hash==protocol_hash,'job protocol hash mismatch')
        need(all(item[k]==v for k,v in definition['runtime_contract'].items()),'job runtime contract mismatch')
        need(spec.key not in jobs,'duplicate immutable job key');jobs[spec.key]=spec;wanted[key]=spec.key
    need(all(value is not None for value in wanted.values()),'incomplete registered run matrix')
    validate_replicate_factors(matrix,fixture=fixture)
    return jobs

def _load_job(directory,spec,plan,matrix):
    directory=Path(directory)
    need(directory.name==spec.key and read(directory/'spec.json')==asdict(spec),'job identity/source/spec mismatch')
    marker=read(directory/'complete.json');result=read(directory/'result.json')
    need(marker=={'job_key':spec.key,'result_sha256':sha(directory/'result.json')},'terminal result checksum mismatch')
    need(result.get('job_key')==spec.key and result.get('outcome') in ('completed','policy_failure'),'unsealed or invalid terminal outcome')
    need((result['outcome']=='policy_failure')==bool(result.get('policy_failure')),'policy failure classification mismatch')
    events=[json.loads(line) for line in (directory/'attempts.jsonl').read_text().splitlines()]
    active=None;settled={};starts=[];previous=None
    for event in events:
        attempt=event['attempt'];kind=event['event']
        if kind=='started':
            need(active is None and attempt not in starts and previous in (None,'infrastructure_failure'),'only explicit infrastructure failures may be retried')
            need(event.get('job_key')==spec.key,'attempt job identity mismatch');starts.append(attempt);active=attempt
        elif kind in ('completed','infrastructure_failure'):
            need(active==attempt and attempt not in settled,'duplicate/out-of-order attempt settlement')
            costs(event['costs'])
            if kind=='infrastructure_failure':need(bool(event.get('reason')),'infrastructure reason missing')
            else:need(event.get('policy_failure')==result.get('policy_failure'),'terminal policy receipt mismatch')
            settled[attempt]=event;active=None;previous=kind
        else:raise ValueError('unrecognized attempt journal event')
    need(0<len(starts)<=plan['infrastructure_retry']['maximum_attempts'],'registered attempt ceiling exceeded')
    need(starts[-1]==result['attempt'],'terminal result is not the final registered attempt')
    costs(result['costs'])
    if active is not None:
        need(active==result['attempt'],'unknown unfinished physical attempt')
        # Result persisted before the final journal append is an explicit known
        # completion only because complete.json seals these exact result bytes.
        settled[active]={'event':'completed','costs':result['costs'],'policy_failure':result.get('policy_failure')}
    else:
        need(previous=='completed' and settled[result['attempt']]['costs']==result['costs'],'conflicting terminal cost receipt')
    need(set(starts)==set(settled),'unsettled physical attempt cost')
    totals={k:sum(event['costs'][k] for event in settled.values()) for k in COST_KEYS}
    extra_keys=set().union(*(set(e['costs']) for e in settled.values()))-set(COST_KEYS)
    extra_costs={k:{'observed':sum(e['costs'].get(k,0) for e in settled.values()),
                    'missing_attempts':sum(k not in e['costs'] for e in settled.values())} for k in sorted(extra_keys)}
    metrics=result['metrics'];block=matrix['suites'][spec.suite]['blocks'][spec.block]
    policies=matrix['methods'][spec.method].get('deployment_policy_sha256')
    if policies is not None:need(metrics.get('policy_sha256')==policies[str(spec.policy_seed)],'executed deployment policy hash differs from selected matrix')
    world=block['realizations'][str(spec.realization)]
    provenance={'job_key':spec.key,'runtime_source_sha256':matrix['methods'][spec.method]['runtime_source']['sha256'],
                'block_sha256':block['block_sha256'],'realization':spec.realization,
                'world_seed':world['world_seed'],'scenario_sha256':world['scenario_sha256']}
    need(metrics.get('analysis_provenance')==provenance,'metric/source/scenario provenance mismatch')
    expected_status='policy_failed' if result['outcome']=='policy_failure' else 'completed'
    need(metrics.get('status')==expected_status,'terminal metric status mismatch')
    if plan['evidence_class']!='synthetic_analysis_fixture':
        expected_evidence='non_generative_development' if spec.method in ('CLASSICAL','MAPPO') else 'live_development'
        need(metrics.get('evidence_class')==expected_evidence,'synthetic or missing execution evidence cannot enter real analysis')
    row={'method':spec.method,'suite':spec.suite,'block':spec.block,'seed':spec.policy_seed,'realization':spec.realization,
         'completion':metrics['completion'],'issued_tasks':metrics['issued_tasks'],'valid_tasks':metrics['valid_tasks'],
         'issued_weight':metrics['weighted_denominator'],'valid_weight':metrics['weighted_numerator'],
         'valid_latencies':metrics['valid_latencies_seconds'],'radio_bytes':metrics['radio_bytes'],
         'runtime_gpu_seconds':totals['gpu_seconds'],'structural_violations':metrics['structural_violations'],
         'outcome':result['outcome'],'physical_attempts':len(starts),'physical_costs':totals,'extra_costs':extra_costs,'metrics':metrics,'job_key':spec.key}
    practical_metrics([row])
    need(number(row['completion']) and math.isclose(row['completion'],row['valid_weight']/row['issued_weight'],rel_tol=0,abs_tol=1e-12),'weighted score does not reconcile with raw numerator/denominator')
    for key in ('decision_requests','model_requests','late_plans','plan_rejections'):
        need(count(metrics.get(key)),'missing nonnegative failure/request counter '+key)
    need(metrics['late_plans']<=metrics['decision_requests'],'late plans exceed decisions')
    need(metrics['model_requests']==result['costs']['requests'],'terminal model requests differ from physical attempt accounting')
    receipt={'spec':reference(directory/'spec.json'),'result':reference(directory/'result.json'),
             'complete':reference(directory/'complete.json'),'attempts':reference(directory/'attempts.jsonl'),
             'attempt_count':len(starts),'costs':totals,'extra_costs':extra_costs}
    return row,receipt

def load_matrix(plan_path,index_path,*,fixture=False):
    plan,protocol,matrix=_validate_plan(plan_path,fixture);jobs=_matrix(plan,protocol,matrix,fixture)
    index=read(index_path)
    need(set(index)=={'schema','job_directories'} and index['schema']=='gprme.analysis_index.v1','analysis index schema')
    need(set(index['job_directories'])==set(jobs),'missing/extra required job directories; complete-case deletion forbidden')
    rows=[];receipts={}
    for key in sorted(jobs):
        row,receipt=_load_job(index['job_directories'][key],jobs[key],plan,matrix);rows.append(row);receipts[key]=receipt
    return plan,protocol,matrix,rows,receipts

def selection_receipt(plan_path,index_path,*,fixture=False):
    plan,protocol,matrix,rows,receipts=load_matrix(plan_path,index_path,fixture=fixture)
    need(plan['stage']=='validation_selection','selection must use validation-only matrix')
    summary={}
    for method in COMPARATORS:
        selected=[r for r in rows if r['method']==method]
        ratios=[]
        for row in selected:
            numerator,denominator=row['valid_weight'],row['issued_weight']
            need(all(number(v) and int(v)==v for v in (numerator,denominator)),'integer raw task-weight sums required for exact comparator rank')
            ratios.append(Fraction(int(numerator),int(denominator)))
        exact=sum(ratios,Fraction())/len(ratios)
        summary[method]={'suite':'VALIDATION_STRESS','completion':fmean(r['completion'] for r in selected),
                         'completion_exact':{'numerator':exact.numerator,'denominator':exact.denominator},
                         'gpu_seconds':fmean(r['runtime_gpu_seconds'] for r in selected)}
    # Preserve displayed recorded means and registered cost/method tie rules.
    # Rank the exact integer-weight ratios so binary64 noise cannot break a tie.
    select_comparators(summary) # Historical completeness/finite-value validation.
    key=lambda method:(-Fraction(summary[method]['completion_exact']['numerator'],summary[method]['completion_exact']['denominator']),summary[method]['gpu_seconds'],method)
    selected={'H1':min(COMPARATORS,key=key),'H3':min(('CLASSICAL','MAPPO'),key=key)}
    return {'schema':'gprme.comparator_selection.v1','evidence_class':plan['evidence_class'],
            'input_plan':reference(plan_path),'input_index':reference(index_path),
            'analysis_source_sha256':analysis_sources(),'summary':summary,'selected':selected,
            'selection_arithmetic':'exact mean of integer-weight completion ratios; displayed recorded means retained',
            'cost_tie_rule':'lower mean deployment allocation per required episode, including infrastructure attempts; then method ID',
            'averaging':'nested realizations, policy/generation cohorts and validation stress blocks equally weighted (balanced matrix)',
            'replicate_factors':matrix.get('replicate_factors'),
            'jobs':receipts}

def _optional_endpoints(plan,rows):
    result={};definitions=plan.get('endpoint_definitions',{})
    ref=definitions.get('evidence_age')
    if ref is None:result['evidence_age']={'status':'incomplete','reason':'no prospectively declared definition'}
    else:
        definition=checked(ref)
        need(definition.get('endpoint')=='evidence_age' and definition.get('unit')=='seconds' and definition.get('definition'),'explicit evidence-age definition required')
        values=[];missing=[]
        for row in rows:
            data=row['metrics'].get('valid_evidence_ages_seconds')
            if data is None:missing.append(row['job_key']);continue
            need(len(data)==row['valid_tasks'] and all(number(v) and v>=0 for v in data),'invalid defined evidence-age observations')
            values.extend(data)
        result['evidence_age']={'status':'incomplete' if missing else 'complete','definition':ref,'missing_jobs':missing,
            'valid_reports_with_data':len(values),'mean_seconds':fmean(values) if values and not missing else None,
            'p95_seconds':quantile(values,.95) if values and not missing else None,'quantile_rule':'R_type7; conditional on valid reports'}
    ref=definitions.get('recovery')
    if ref is None:result['recovery']={'status':'incomplete','reason':'no prospectively declared event/censoring definition'}
    else:
        definition=checked(ref)
        need(definition.get('endpoint')=='recovery' and definition.get('event_definition') and definition.get('censoring_rule') and definition.get('origin'),'explicit recovery origin/event/censoring definition required')
        observations=[];missing=[]
        for row in rows:
            value=row['metrics'].get('recovery')
            if value is None:missing.append(row['job_key']);continue
            need(type(value.get('eligible')) is bool,'explicit recovery eligibility required')
            if not value['eligible']:continue
            need(type(value.get('recovered')) is bool and type(value.get('censored')) is bool and value['censored'] is not value['recovered'],'recovery event/censor flag mismatch')
            need(number(value.get('elapsed_seconds')) and value['elapsed_seconds']>=0,'nonnegative observed/censored recovery time required')
            observations.append({'job_key':row['job_key'],**value})
        result['recovery']={'status':'incomplete' if missing else 'complete_observations','definition':ref,'missing_jobs':missing,
            'eligible_runs':len(observations),'unrecovered_fraction':sum(not o['recovered'] for o in observations)/len(observations) if observations and not missing else None,
            'censored_observations':observations,'time_estimator':'none; censoring retained without inventing a survival estimator'}
    return result

def _practical(plan,rows):
    output={}
    for method in sorted({r['method'] for r in rows}):
        for suite in sorted({r['suite'] for r in rows}):
            group=[r for r in rows if r['method']==method and r['suite']==suite]
            metrics=practical_metrics(group);decisions=sum(r['metrics']['decision_requests'] for r in group)
            metrics.update(physical_costs={k:sum(r['physical_costs'][k] for r in group) for k in COST_KEYS},
                physical_attempts=sum(r['physical_attempts'] for r in group),policy_failure_episodes=sum(r['outcome']=='policy_failure' for r in group),
                decision_requests=decisions,model_requests=sum(r['metrics']['model_requests'] for r in group),
                late_plans=sum(r['metrics']['late_plans'] for r in group),plan_rejections=sum(r['metrics']['plan_rejections'] for r in group),
                extra_attempt_costs={r['job_key']:r['extra_costs'] for r in group},
                measured_energy_status='separately retained when supplied; absent fields are unmeasured, never zero',
                per_policy_seed={str(seed):{'mean_completion':fmean(r['completion'] for r in group if r['seed']==seed),
                    'episodes':sum(r['seed']==seed for r in group)} for seed in sorted({r['seed'] for r in group})},
                cost_scope='deployment attempts in this matrix only; development/search costs separate and not imputed',
                historical_p95=[{'job_key':r['job_key'],'value':r['metrics'].get('p95_valid_latency_seconds')} for r in group],
                optional_endpoints=_optional_endpoints(plan,group))
            output[method+'/'+suite]=metrics
    return output

def analyze(plan_path,index_path,*,fixture=False):
    plan,protocol,matrix,rows,receipts=load_matrix(plan_path,index_path,fixture=fixture)
    need(plan['stage']=='confirmatory','confirmatory stage required')
    selection=checked(plan['comparator_selection'])
    need(selection==selection_receipt(selection['input_plan']['path'],selection['input_index']['path'],fixture=fixture),'comparator selection receipt not reproducible from sealed validation')
    checked(selection['input_plan']);checked(selection['input_index'])
    selection_plan=read(selection['input_plan']['path']);selection_matrix=checked(selection_plan['matrix'])
    worlds=lambda m:{v['world_seed'] for suite in m['suites'].values() for b in suite['blocks'].values() for v in b['realizations'].values()}
    scenarios=lambda m:{v['scenario_sha256'] for suite in m['suites'].values() for b in suite['blocks'].values() for v in b['realizations'].values()}
    blocks=lambda m:{b['block_sha256'] for suite in m['suites'].values() for b in suite['blocks'].values()}
    need(not worlds(matrix)&worlds(selection_matrix) and not scenarios(matrix)&scenarios(selection_matrix) and not blocks(matrix)&blocks(selection_matrix),'validation/test scenario overlap')
    for method in COMPARATORS:
        need(matrix['methods'][method]==selection_matrix['methods'][method],'test policy/runtime cohort differs from validation selection')
    compare_replicate_factors(matrix,selection_matrix)
    pairs={};expected_seeds={m:v['policy_seeds'] for m,v in matrix['methods'].items()}
    for suite,definition in matrix['suites'].items():
        if suite=='external':continue
        for i,method in enumerate(METHODS):
            for comparator in METHODS[i+1:]:
                key='/'.join((suite,method,comparator))
                pairs[key]=crossed_effect(rows,method,comparator,suite,definition['blocks'],expected_seeds,
                    realizations=definition['realizations'],resamples=plan['bootstrap']['resamples'],seed=plan['bootstrap']['seed'],
                    matched_policy_seeds=matched_policy_pairs(matrix,method,comparator))
    selected=selection['selected'];mapping={'H1':('stress','FULL',selected['H1']),
        'H2':('stress','FULL','ORDINARY_QD'),'H3':('composition','FULL',selected['H3']),'G1':('healthy','FULL',selected['H1'])}
    expected_hypotheses={'H1':('stress',.05),'H2':('stress',.02),'H3':('composition',.03),'G1':('healthy',-.02)}
    for key,(suite,margin) in expected_hypotheses.items():
        need(protocol['hypotheses'][key]['suite']==suite and protocol['hypotheses'][key]['minimum_difference']==margin,'registered hypothesis suite/margin differs')
    need(protocol['hypotheses']['G2']['max_executed_structural_violations']==0,'registered structural guardrail differs')
    effects={key:pairs['/'.join(value)] for key,value in mapping.items()}
    decision=conjunction(effects,sum(r['structural_violations'] for r in rows),len(rows),len(matrix['jobs']))
    return {'schema':'gprme.aggregate_result.v1','evidence_class':plan['evidence_class'],
        'confirmatory_evidence':not fixture,'input_plan':reference(plan_path),'input_index':reference(index_path),
        'analysis_source_sha256':analysis_sources(),'comparator_selection':plan['comparator_selection'],'jobs':receipts,
        'primary_estimand':'equal block and policy/generation-seed means after nested-realization averaging; explicit registered replicate factors',
        'replicate_factors':matrix.get('replicate_factors'),
        'hypothesis_bindings':{k:list(v) for k,v in mapping.items()},'effects':effects,'conjunction':decision,
        'all_pairwise':pairs,'pairwise_scope':'descriptive intervals; no separate multiplicity-adjusted individual claims',
        'practical':_practical(plan,rows),'bootstrap':plan['bootstrap'],
        'missing_external_suite':'external' not in matrix['suites'],
        'scope':'sealed matrix/provenance/retry/denominator audit; does not replace independent physical-evidence verification or power assessment'}

#!/usr/bin/env python3
"""Version2 clock repair of complete-only compact-study audit and descriptive analysis; no experiments.

Gateway completion, charged occupancy, live-role arithmetic, private request
journals and physical usage are reconstructed from retained causal records.
Service/activity readers extend the independently tested descriptor auditor to
N8/N16/N24 and causal gauge truth. Missing events never acquire numerical scores.
"""
import argparse,collections,gzip,hashlib,json,math,os,sys,time
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import fmean
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def require(ok,message):
    if not ok:raise AssertionError(message)
def near(a,b,message):require(math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-7),message)
def rows(p):
    p=Path(p)
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:return [json.loads(line) for line in f]
def chain(p):
    result=[];previous='0'*64
    for i,r in enumerate(rows(p)):
        v=r['payload'];require(v['sequence']==i and v['previous_hash']==previous and digest(v)==r['sha256'],'journal hash chain changed')
        previous=r['sha256'];result.append(v)
    return result
def recompute_service(events,network,world,tasks,genome):
    """Join same-key queues FIFO, as frozen Network.send records call order."""
    observations={};hosts={'a'+str(i):'h'+str(i) for i in range(len(world.bodies))};resolved={};sent={}
    fresh=genome['message_priorities'].index('fresh_evidence')+1
    queued=collections.defaultdict(list)
    for row in network:
        if row['kind']=='message_queued':queued[(row['time'],row['sender'],row['receiver'],row['priority'],row['bytes'])].append(row)
    fields=('id','sensor','host','acquired','x','y','value','modality','quality')
    for event in events:
        if event['kind']=='child_started':hosts[event['agent']]=event['host']
        elif event['kind']=='observation':
            require(event['id'] not in observations,'duplicate trusted acquisition')
            require(event['sensor']=='s'+event['host'][1:],'sensor/host identity')
            observations[event['id']]={key:event[key] for key in fields}
        elif event['kind']=='plan_reference_resolved':resolved[(event['agent'],event['time'])]=event['observation']
        elif event['kind']=='primitive_executed' and event['op']=='transmit':
            peer,*ids=event['args'];ids=[resolved[(event['agent'],event['time'])] if value=='$sample' else value for value in ids]
            require(all(value in observations for value in ids),'transmission lacks prior trusted acquisition')
            source=hosts[event['agent']];payload={'sender':source,'receiver':peer,'payload':{'kind':'evidence','observations':[observations[value] for value in ids]}}
            size=len(canonical(payload).encode());size+=32*math.ceil(size/480)
            key=(event['time'],source,peer,fresh,size);matches=queued.get(key,[])
            require(bool(matches),'missing physical evidence queue join '+str(key))
            message=matches.pop(0)['message'];require(message not in sent,'duplicate evidence message');sent[message]=ids
    require(not any(queue for key,queue in queued.items() if key[1].startswith('h') and key[3]==fresh),'unmatched evidence queue')
    gateway={name:{} for name in world.gateways};completed={};delivered=set()
    for event in network:
        if event['kind']!='message_delivered':continue
        require(event['message'] not in delivered,'duplicate delivery');delivered.add(event['message'])
        if event['message'] not in sent or event['receiver'] not in gateway:continue
        held=gateway[event['receiver']];held.update((oid,observations[oid]) for oid in sent[event['message']]);now=event['time']
        for task in tasks:
            if task['id'] in completed or task['gateway']!=event['receiver'] or not task['release']<=now<=task['deadline']+1e-9:continue
            valid=[]
            for observation in held.values():
                truth=world.truth(observation['x'],observation['y'],observation['acquired'])
                if (task['release']<=observation['acquired']<=now and now-observation['acquired']<=task['max_age']+1e-9
                    and observation['modality']==task['modality'] and math.dist([observation['x'],observation['y']],[task['x'],task['y']])<=2
                    and abs(observation['value']-truth)<=.06):valid.append(observation)
            if len({o['sensor'] for o in valid})>=task['sources']:completed[task['id']]={'time':now,'observations':sorted(o['id'] for o in valid)}
    reported={e['task']:{'time':e['time'],'observations':sorted(e['observations'])} for e in events if e['kind']=='valid_task'}
    require(reported==completed,'independent gateway score differs from recorded valid tasks')
    return completed,{'trusted_acquisitions':len(observations),'joined_evidence_transmissions':len(sent),
                      'delivered_evidence_messages':sum(mid in delivered for mid in sent)}

def activity(events,ledger_path,horizon,*,bodies=8,parent=None,event_offset=0):
    """Reconstruct end-of-tick charged occupancy and actually live agents."""
    records=chain(ledger_path);require(records,'empty conserved ledger')
    if parent is None:
        initial=[e for e in events if e['kind']=='initialize']
        require(len(initial)==1 and initial[0]['time']==0,'exact initial event required')
        count=initial[0]['agents'];require(count==bodies and initial[0]['credits']==2*bodies,'reference population changed')
        marker=next((i for i,p in enumerate(records) if p['action']=='acknowledge:initial:a'+str(bodies-1)),None)
        require(marker is not None,'initial acknowledged ledger absent')
        baseline=records[marker]['data'];changes=records[marker+1:]
        alive={'a'+str(i):'h'+str(i) for i in range(count)}
        charged_integral=live_integral=0.;role_changes=0;start=0.
    else:
        require(records[0]['action']=='branch_restore' and records[0]['data']==parent['ledger']['data'],'branch ledger baseline differs')
        baseline=records[0]['data'];changes=records[1:];start=parent['engine']['now']
        alive={aid:a['state']['host'] for aid,a in parent['agents'].items() if a['state']['alive']}
        charged_integral=parent['engine']['charged_integral'];live_integral=parent['engine']['live_seconds']
        role_changes=parent['engine']['role_changes']
    supply=records[0]['credits'];require(supply==2*bodies,'credit supply changed')
    charged=lambda data:sum(c['state']!='F' for c in data['credits'])
    initial_charged=charged(baseline);charge=initial_charged
    charged_integral+=charge*(horizon-start);live_integral+=len(alive)*(horizon-start)
    operations={op:v['agent'] for op,v in baseline['operations'].items()};agent_ops={v:k for k,v in operations.items()}
    expected=[];event_charged=[]
    for e in events[event_offset:]:
        if e['time']<=start:continue
        require(start<e['time']<=horizon,'activity outside registered interval')
        tick=round(e['time']/.1);near(e['time'],tick*.1,'activity event tick')
        remaining=horizon-e['time']+.1
        if e['kind']=='child_reserved':
            require(e['operation'] not in operations and e['agent'] not in agent_ops,'duplicate successful reservation')
            operations[e['operation']]=e['agent'];agent_ops[e['agent']]=e['operation']
            expected.append(('reserve:'+e['operation'],1));charge+=1;charged_integral+=remaining
        elif e['kind']=='child_started':
            require(e['agent'] not in alive and operations.get(e['operation'])==e['agent'],'unreserved or duplicate child')
            alive[e['agent']]=e['host'];live_integral+=remaining
        elif e['kind']=='agent_retired':
            require(e['agent'] in alive,'retiring nonlive actor')
            del alive[e['agent']];live_integral-=remaining;charged_integral-=remaining;charge-=1
            expected.append(('terminate:'+agent_ops[e['agent']],-1))
        elif e['kind']=='host_failed':
            dead=[a for a,h in alive.items() if h==e['host']]
            for aid in dead:del alive[aid]
            live_integral-=len(dead)*remaining
        elif e['kind']=='role_changed':role_changes+=1
        event_charged.append((e['time'],charge))
    actual=[];previous=baseline
    for p in changes:
        require(p['credits']==supply and len(p['data']['credits'])==supply,'credit conservation')
        states=[c['state'] for c in p['data']['credits']]
        require(set(states)<={'F','P','A','Q'},'unknown ledger state')
        by_host=Counter(c['host'] for c in p['data']['credits'] if c['state']!='F')
        require(all(v<=p['host_capacity'] for v in by_host.values()),'host capacity exceeded')
        delta=charged(p['data'])-charged(previous)
        if delta:actual.append((p['action'],delta))
        else:require(not p['action'].startswith(('reserve:','terminate:')),'unaccounted idempotent admission/release')
        previous=p['data']
    require(actual==expected,'ledger occupancy changes lack matching timed events')
    require(charged(previous)==charge,'terminal charge differs')
    return {'charged_credit_seconds':charged_integral,'credit_supply':supply,
        'live_agent_seconds':live_integral,'role_changes':role_changes,
        'charged_at_start':initial_charged,'charged_at_end':charge,'alive_at_end':len(alive),
        'timed_occupancy_changes':len(expected)}

def journal(directory,*,generative):
    dispatch={};seals={};collections={}
    for payload in chain(directory/'inference_journal.jsonl'):
        row=payload['value'];ticket=row['ticket'];kind=row['event']
        if kind=='dispatch':
            require(ticket not in dispatch and ticket==row['owner']+':'+row['request_id'],'unique dispatch owner')
            require(row['generative'] is generative and row.get('timing') is None,'measured wall timing only')
            require(digest(row['context'])==row['context_sha256'],'private context hash')
            dispatch[ticket]=row
        elif kind=='completion':
            require(ticket in dispatch and ticket not in seals,'unique completion after dispatch')
            seals[ticket]=row
        elif kind=='collection':
            key=(ticket,row['observer']);require(ticket in seals and key not in collections,'unique observed collection')
            near(row['dt'],.1,'collector timestep');near(row['time'],row['tick']*.1,'collector tick')
            near(row['causal_available_sim_time'],seals[ticket]['available_sim_time'],'collection causal clock')
            if row['phase']=='ordinary_controller_collection':
                require(row['actor_alive'] and row['time']+1e-8>=seals[ticket]['available_sim_time'],'causally unavailable/inactive collection')
                eligible=row['time']
            else:
                require(row['phase']=='terminal_drain','unknown collection phase')
                eligible=max(seals[ticket]['available_sim_time'],round(row['time']+.1,8))
            near(row['observational_replay_available_sim_time'],eligible,'observer availability receipt')
            collections[key]=row
        else:raise AssertionError('unknown journal event')
    require(set(dispatch)==set(seals),'unsealed physical work')
    for ticket,d in dispatch.items():
        s=seals[ticket];require((ticket,d['owner']) in collections,'owner never settled')
        if s['error']:
            require(s['response'] is None and s['error']['category'] in ('LocalPromptLimit','InvalidPlan'),
                    'nonpolicy inference failure cannot seal a completed pilot')
            finished=s['physical_completed_monotonic']
        else:
            require(s['response'] is not None,'missing response');finished=s['response']['completed_monotonic']
            if generative:
                require(isinstance(finished,(int,float)) and isinstance(s['physical_completed_monotonic'],(int,float)),
                        'generative physical completion stamp missing')
                near(finished,s['physical_completed_monotonic'],'physical completion stamp')
            else:
                require(finished is None and s['physical_completed_monotonic'] is None and not s['response']['generated'],
                        'reference response must not claim physical model completion')
        if generative:
            require(isinstance(finished,(int,float)) and math.isfinite(finished),'generative physical completion stamp missing')
            near(s['available_sim_time'],max(d['minimum_ready_sim_time'],finished-d['wall_origin']),
                 'physical completion offset availability')
        else:
            near(s['available_sim_time'],d['minimum_ready_sim_time'],'reference completion availability')
    return dispatch,seals,collections


def audit_row(config,root,row,result,policy):
    payload=result['metrics'];metrics=payload['metrics'];directory=Path(payload['directory']);record=config['world_registry']['worlds'][row['world_id']]
    common={'phase':row['phase'],'world_id':row['world_id'],'method':policy['method'],'policy_seed':policy['policy_seed'],
        'policy_key':row['policy_key'],'condition':row['condition'],'engine':row['job']['engine'],'genome_sha256':policy['genome_sha256'],
        'world_sha256':record['world_sha256'],'regime':record.get('regime'),'bodies':len(record['world']['bodies']),
        'result_path':str(root/'jobs'/result['job_key']/'result.json'),'result_sha256':sha(root/'jobs'/result['job_key']/'result.json')}
    if metrics['status']=='data_unavailable':
        require(row['phase']=='transfer' and record['data_available'] is False and metrics['completion'] is None,'unregistered unavailable score')
        return dict(common,status='data_unavailable',completion=None,event_id=record['event_id'],coverage_status=record['coverage_status'],costs=result['costs'])
    require(metrics['evidence_class'] in ('live_development','non_generative_development'),'synthetic evidence cannot enter compact results')
    from gprme.native_evaluation import world_from_record
    world=world_from_record(record)
    if row['phase']=='transfer':
        from gprme.replay import ReplayWorld,load_replay
        world=ReplayWorld.from_world(world,load_replay(ROOT,record['event_id'],simulation_horizon=180.,frozen_protocol_path=root/'freeze.json'))
    events=rows(directory/'events.jsonl.gz');network=rows(directory/'network_events.jsonl.gz')
    tasks=record['world']['tasks'];complete,service=recompute_service(events,network,world,tasks,policy['genome'])
    numerator=sum(t['weight'] for t in tasks if t['id'] in complete);denominator=sum(t['weight'] for t in tasks)
    require(metrics['weighted_numerator']==numerator and metrics['weighted_denominator']==denominator and metrics['valid_tasks']==len(complete),'independent task score differs')
    near(metrics['completion'],numerator/denominator,'completion fraction')
    act=activity(events,directory/'ledger.jsonl',world.horizon,bodies=len(world.bodies))
    near(metrics['charged_fraction'],act['charged_credit_seconds']/(act['credit_supply']*world.horizon),'charged occupancy integral')
    near(metrics['role_switch_descriptor'],10*act['role_changes']/act['live_agent_seconds'] if act['live_agent_seconds'] else 0.,'executed role changes')
    require(metrics['structural_violations']==0 and metrics['physics_steps']==1800,'invariant or horizon failure')
    if row['condition']=='replication_disabled':require(not any(e['kind'] in ('child_reserved','child_started') for e in events),'replication removal violated')
    if row['condition']=='role_changes_disabled':require(not any(e['kind']=='role_changed' for e in events),'role removal violated')
    dispatch,seals,collections=journal(directory,generative=policy['method'] in ('FULL','ORDINARY_QD','SCALAR_EVOLUTION','FIXED_LLM'))
    require(set(dispatch)==set(seals),'request completion journal unsealed')
    if row['condition']=='private_memory_disabled':
        require(all(not d['context']['observations'] and not d['context']['assertions'] and not d['context']['sent'] for d in dispatch.values()),'private retrieval removal violated')
    if row['phase']=='transfer':
        for e in events:
            if e['kind']=='observation':require(e['measurement_metadata']==world.measurement_metadata(e['x'],e['y'],e['acquired']),'gauge provenance/causality changed')
    raw=rows(directory/'raw_records.jsonl.gz');lifecycle=rows(directory/'lifecycle_records.jsonl.gz')
    from gprme.request_evidence import reconcile_request_evidence
    usage=reconcile_request_evidence(raw,lifecycle);require(usage['complete'] and not usage['unresolved_request_ids'],'physical request evidence unsettled')
    physical=[r for r in raw if r.get('server_request')]
    require(len(physical)==len({r['request_id'] for r in physical})==result['costs']['requests']==metrics['model_requests'],'physical model count differs')
    for metric,key in [('prompt_tokens','input_tokens'),('completion_tokens','output_tokens')]:
        require(sum(r[metric] for r in physical)==usage[key]==result['costs'][key],'actual token charge differs')
    settlement=read(directory/'settlement.json');telemetry=settlement['telemetry'];energy=None
    if telemetry is not None:
        samples=rows(directory/'telemetry.jsonl.gz');times=[r['wall_seconds'] for r in samples]
        require(samples and times==sorted(set(times)) and all(r['gpu_uuid']==config['worker_contract']['gpu_uuid'] for r in samples),'GPU telemetry identity/order differs')
        require(telemetry['wall_start']<=times[0]<=times[-1]<=telemetry['wall_end'],'telemetry boundaries')
        near(telemetry['allocated_gpu_seconds'],telemetry['wall_end']-telemetry['wall_start'],'GPU allocation interval')
        near(result['costs']['gpu_seconds'],telemetry['allocated_gpu_seconds'],'charged GPU allocation')
        counters=[r['total_energy_mj'] for r in samples if r.get('total_energy_mj') is not None]
        if telemetry.get('gpu_energy_joules') is not None:
            require(len(counters)>=2 and counters==sorted(counters),'measured GPU energy unavailable/reset');energy=(counters[-1]-counters[0])/1000;near(energy,telemetry['gpu_energy_joules'],'board energy')
        require(all(telemetry['wall_start']<=r['start_wall']<=r['end_wall']<=telemetry['wall_end'] for r in physical),'request outside allocated interval')
    else:require(not physical and result['costs']['gpu_seconds']==0,'missing generative telemetry')
    latencies=sorted(complete[t['id']]['time']-t['release'] for t in tasks if t['id'] in complete)
    require(metrics['valid_latencies_seconds']==latencies,'completion latency differs')
    return dict(common,status=metrics['status'],completion=float(Fraction(int(numerator),int(denominator))),weighted_numerator=numerator,
        weighted_denominator=denominator,bodies=len(world.bodies),task_count=len(tasks),valid_tasks=len(complete),
        charged_fraction=metrics['charged_fraction'],role_switch_descriptor=metrics['role_switch_descriptor'],
        structural_violations=metrics['structural_violations'],mechanism_counts=metrics['mechanism_counts'],
        valid_latencies_seconds=latencies,costs=result['costs'],measured_gpu_energy_joules=energy,
        primitive_counts=dict(Counter(e['op'] for e in events if e['kind']=='primitive_executed')),service_audit=service,
        private_requests=len(dispatch),policy_error_count=len(metrics['policy_errors']),
        metadata_note='CPU energy and loaded-server idle outside metered intervals are unmeasured.')


def mean_exact(values):return sum((Fraction(int(v['weighted_numerator']),int(v['weighted_denominator'])) for v in values),Fraction())/len(values)


def summarize(records):
    methods=['FULL','ORDINARY_QD','SCALAR_EVOLUTION','FIXED_LLM','CLASSICAL','MAPPO'];core=[r for r in records if r['phase']=='test'];worlds=sorted({r['world_id'] for r in core});table=[];values={}
    require(len(worlds)==8 and len(core)==80,'complete core matrix required')
    for method in methods:
        method_rows=[r for r in core if r['method']==method];seeds=sorted({r['policy_seed'] for r in method_rows});expected=2 if method in ('FULL','ORDINARY_QD','SCALAR_EVOLUTION','MAPPO') else 1
        require(len(seeds)==expected and len(method_rows)==8*expected,'missing core cohort or world')
        values[method]={w:mean_exact([r for r in method_rows if r['world_id']==w]) for w in worlds}
        cohort_means={str(s):float(mean_exact([r for r in method_rows if r['policy_seed']==s])) for s in seeds}
        table.append({'method':method,'cohorts':len(seeds),'episodes':len(method_rows),'mean_completion':float(mean_exact(method_rows)),
            'cohort_means':cohort_means,'world_means':{w:float(v) for w,v in values[method].items()},
            'mean_requests':fmean(r['costs']['requests'] for r in method_rows),'mean_gpu_seconds':fmean(r['costs']['gpu_seconds'] for r in method_rows),
            'observed_structural_violations':sum(r['structural_violations'] for r in method_rows)})
    contrasts=[]
    for method in methods[1:]:
        diffs={w:values['FULL'][w]-values[method][w] for w in worlds}
        contrasts.append({'comparison':'FULL minus '+method,'mean_difference':float(sum(diffs.values(),Fraction())/8),'paired_world_differences':{w:float(v) for w,v in diffs.items()},'observed_min':float(min(diffs.values())),'observed_max':float(max(diffs.values())),'confidence_interval':None,'population_inference':False})
    auxiliary={}
    for phase in ('mechanism','scaling','native','transfer'):
        selected=[r for r in records if r['phase']==phase];groups={}
        for r in selected:
            key='|'.join(str(r.get(k)) for k in ('method','policy_seed','condition','engine','bodies'))
            groups.setdefault(key,[]).append(r)
        auxiliary[phase]=[{'group':k,'declared_rows':len(v),'available_rows':sum(r['completion'] is not None for r in v),
            'mean_completion':float(mean_exact([r for r in v if r['completion'] is not None])) if any(r['completion'] is not None for r in v) else None,
            'world_points':{r['world_id']:r['completion'] for r in v}} for k,v in groups.items()]
    return {'core_table':table,'paired_contrasts':contrasts,'auxiliary':auxiliary,'inference':'Finite realized policies and worlds only; observed ranges are not confidence intervals.','transfer_coverage':{'declared_events':4,'available_events':3,'missing_event':'ext-cumberland-2010','missing_method_event_rows':3}}


def audit_searches(config):
    from gprme.aggregate import checked
    from gprme.orchestration import sealed_evaluation,require_live_evaluation
    from gprme.mutation import audit_mutation_journal
    queue=checked(config['search_queue']);summaries=[]
    for item in queue['items']:
        directory=Path(item['directory']);cfg=checked(item['configuration']);closure=read(directory/'compact_search_complete.json')
        checkpoint=checked(closure['final_checkpoint']);state=checkpoint['search'];cost=checked(closure['costs'])
        require(len(state['history'])==6 and state['pending'] is None and not cost['unknown'],'incomplete compact search')
        archive={};population={};history=[];logical_gpu=0.
        quality=lambda c:(-c['quality'],c['gpu_seconds'],c['genome_hash'])
        scalar=lambda c:(-(c['quality']+.5*c['recovery']),c['gpu_seconds'],c['genome_hash'])
        for index,event in enumerate(state['history']):
            require(event['proposal']==index,'proposal order changed')
            tx=directory/'search/proposals'/f'{index:06d}';proposal=read(tx/'proposal.json');meter=read(tx/'mutation_meter.json')
            require(proposal['terminal_sha256']==sha(tx/'mutation_journal/terminal.jsonl') and proposal['meter_sha256']==sha(tx/'mutation_meter.json'),'mutation receipt changed')
            mutation=audit_mutation_journal(tx/'mutation_journal');require(mutation['status']=='settled' and mutation['http_dispatch_intents']==1,'mutation physical work unsealed')
            near(event['mutation_gpu_seconds'],meter['allocated_gpu_seconds'],'mutation allocation differs');logical_gpu+=event['mutation_gpu_seconds']
            row={'proposal':index,'status':event['status'],'mutation_gpu_seconds':event['mutation_gpu_seconds']}
            if event['status']=='evaluated':
                paths=list((directory/'evaluation').glob(f'candidate-{index}-*'));require(len(paths)==1,'candidate execution identity ambiguous')
                candidate=paths[0];declaration=read(candidate/'candidate.json');spec=declaration['job']
                job=directory/'evaluation/jobs'/digest(spec);evaluation,result=sealed_evaluation(job,candidate);require_live_evaluation(candidate)
                metrics=evaluation.descriptors(checked(cfg['panel_configuration'])['panel'])
                require(metrics==event['metrics'] and digest(declaration['genome'])==event['genome_hash'],'candidate descriptors/genome changed')
                c=dict(genome=declaration['genome'],genome_hash=event['genome_hash'],**metrics);logical_gpu+=c['gpu_seconds']
                if cfg['method']=='SCALAR_EVOLUTION':
                    previous=population.get(c['genome_hash'])
                    if previous is None or scalar(c)<scalar(previous):population[c['genome_hash']]=c
                    population={v['genome_hash']:v for v in sorted(population.values(),key=scalar)[:4]}
                    inserted=c['genome_hash'] in population;location=None;occupied=len(population)
                else:
                    axis='recovery' if cfg['method']=='FULL' else 'switch';location=(int(c['rho']>=.5),int(c[axis]>=.5))
                    previous=archive.get(location);inserted=previous is None or quality(c)<quality(previous)
                    if inserted:archive[location]=c
                    occupied=len(archive)
                require(event['inserted']==inserted and event['occupied']==occupied and event['cell']==(list(location) if location is not None else None),'independent compact archive transition differs')
                row.update(genome_sha256=c['genome_hash'],quality=c['quality'],rho=c['rho'],recovery=c['recovery'],switch=c['switch'],occupied=occupied,inserted=inserted,cell=event['cell'])
            history.append(row)
        expected_archive=[{'cell':list(k),'candidate':v} for k,v in archive.items()]
        require(digest(expected_archive)==digest(state['archive']) and digest(list(population.values()))==digest(state['population']),'independent final archive/population differs')
        near(logical_gpu,state['total_gpu_seconds'],'logical candidate/mutation allocation differs')
        summaries.append({'id':item['id'],'method':cfg['method'],'policy_seed':cfg['policy_seed'],'history':history,'occupied':len(population) if population else len(archive),'maximum_capacity':4,
            'distinct_evaluated_genomes':len({r['genome_sha256'] for r in history if 'genome_sha256' in r}),'costs':cost['observed_costs'],
            'completion_sha256':sha(directory/'compact_search_complete.json'),'audit_scope':'Physical request WAL, artifact hashes, descriptor arithmetic and independent archive/scalar transitions; no model rerun.'})
    require(len(summaries)==6,'six paired compact search runs required')
    return summaries


def analyze(bundle):
    bundle=Path(bundle).resolve();config=read(bundle/'configuration.json');root=Path(config['run_root'])
    # This first gate precedes matrix/result/quality reads.
    require((root/'study_complete.json').exists(),'entire compact matrix must close before analysis')
    complete=read(root/'study_complete.json');require(complete['status']=='all_prospective_compact_rows_accounted' and complete['data_unavailable_rows']==3,'complete fixed scope/missing-data reconciliation required')
    sys.path.insert(0,str(bundle/'source'))
    from gprme.compact_evaluation import CompactCoordinator
    from gprme.aggregate import checked
    from gprme.compact_scope import protocol
    protocol(config['compact_protocol']);records=[];source_inventory={p.name:sha(p) for p in (bundle/'source/gprme').glob('*.py')}
    require(source_inventory==config['worker_contract']['source_sha256'],'frozen evaluation sources changed')
    for phase in ('validation','evaluation'):
        folder=root/phase;freeze=read(folder/'freeze.json');matrix=checked(freeze['matrix']);closure=checked(complete[phase]);require(closure['rows']==len(matrix['jobs']),'complete row census differs')
        require(checked(closure['freeze'])==freeze,'completion references another freeze')
        coordinator=CompactCoordinator(folder,config,freeze,matrix,None,resume=True)
        for row in matrix['jobs']:
            from gprme.compact_scope import require_job_freeze
            from gprme.jobs import JobSpec
            require_job_freeze(freeze,JobSpec(**dict(row['job'],protocol_hash=freeze['protocol_hash'])))
            result=coordinator.completed(row);require(result is not None,'registered row absent')
            records.append(audit_row(config,folder,row,result,matrix['policies'][row['policy_key']]))
    searches=audit_searches(config)
    result={'schema':'gprme.compact_study_results.v1','status':'all_scoped_rows_independently_audited_and_descriptively_analyzed','confirmatory':False,
        'study_completion':{'path':str(root/'study_complete.json'),'sha256':sha(root/'study_complete.json')},'configuration_sha256':sha(bundle/'configuration.json'),
        'auditor_sha256':sha(__file__),'actual_new_model_calls':0,'validation_rows':sum(r['phase']=='validation' for r in records),'evaluation_rows':148,
        'executed_evaluation_episodes':145,'data_unavailable_rows':3,'records':records,'summary':summarize(records),'searches':searches,'retained_prior_training':read(ROOT/'data/manifests/compact_training_stop_v1.json'),'closed_prior_development_costs':{'reference':{'path':str(ROOT/'data/manifests/closed_development_costs_through_v5.json'),'sha256':sha(ROOT/'data/manifests/closed_development_costs_through_v5.json')},'totals':read(ROOT/'data/manifests/closed_development_costs_through_v5.json')['totals']},'original_descriptor_audit':{'reference':{'path':str(ROOT/'data/manifests/descriptor_pilot_v1/independent_audit.json'),'sha256':sha(ROOT/'data/manifests/descriptor_pilot_v1/independent_audit.json')},'physical_costs':read(ROOT/'data/manifests/descriptor_pilot_v1/independent_audit.json')['physical_costs']},
        'original_hypotheses_status':'Not tested by this compact experiment; original full protocol remains incomplete.',
        'limitations':['Two search cohorts and one runtime generation per world do not establish algorithmic population superiority.','Fixed four-cell grid, six attempts and fixed scalar lambda are a small exploratory budget; empty cells and ineffective truncation are reported.','MAPPO is lightly trained at360000transitions; fixed LLM is untuned. All prior excess training costs remain charged.','Native ordinary sensitivity is not force certification, snapshot validation or equivalence to reference physics.','Gauge replay is uniform temporal forcing with synthetic geometry and observation-time availability assumptions; one preselected event is unavailable.','No p-values, bootstrap confidence intervals, empirical power or original margin claims are made.']}
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--bundle',required=True);ap.add_argument('--out',required=True);a=ap.parse_args();start=time.monotonic();cpu=time.process_time();result=analyze(a.bundle)
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'status':result['status'],'validation_rows':result['validation_rows'],'evaluation_rows':148,'analysis_wall_seconds':time.monotonic()-start,'analysis_cpu_seconds':time.process_time()-cpu,'output_sha256':sha(out)}),flush=True)

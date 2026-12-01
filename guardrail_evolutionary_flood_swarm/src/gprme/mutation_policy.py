"""Versioned mutation admission and ordinary TRAIN feedback; no action policy."""
from __future__ import annotations
import collections
import hashlib
import json
from pathlib import Path
from .schema import canonical,compile_genome
from .record_io import read_records,stream_path

LEGACY_REVISION='legacy_v1'
REVISION='training_feedback_edit_v2'
EXPLORATION_REVISION='training_feedback_delta_v4'
def sampling_for(revision):
    if revision in (EXPLORATION_REVISION,'training_feedback_target_v5'):return {'temperature':1.0,'top_p':1.0,'top_k':-1}
    if revision in (LEGACY_REVISION,REVISION,'training_feedback_delta_v3'):
        return {'temperature':.7,'top_p':.8,'top_k':20}
    raise ValueError('unsupported mutation sampling revision')
FAMILIES={'typed':frozenset(('triggers','memory','message_priorities')),
          'text':frozenset(('delegation','replication','plan'))}
ROLES=('healthy','partition','fault','mixed')
REJECTION_CLASSES=('reflection','reference','unreachable','expired','sensor_period','other')
def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()
def file_digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def rows(path):return read_records(path)
def require(value,message):
    if not value:raise ValueError(message)
def family_for(index):
    require(type(index) is int and index>=0,'nonnegative mutation index required')
    return ('typed','text')[index%2]
def typed_signature(genome):
    return {'triggers':sorted(genome['triggers']),
            'memory':{row['store']:{'order':row['order'],'limit':row['limit']} for row in genome['memory']},
            'message_priorities':genome['message_priorities']}
def assess_edit(parent,child,family):
    """Compare already compiled genomes; never repair or substitute a value."""
    require(family in FAMILIES,'unknown mutation family')
    changed=sorted(k for k in set(parent)|set(child) if parent.get(k)!=child.get(k))
    status=('identity_proposal' if not changed else 'wrong_mutation_family'
            if not set(changed)<=FAMILIES[family] else 'eligible')
    if status=='eligible' and family=='typed' and typed_signature(parent)==typed_signature(child):
        status='no_executable_typed_edit'
    return {'status':status,'family':family,'changed_fields':changed,
            'parent_sha256':digest(parent),'child_sha256':digest(child),
            'executable_typed_sha256':digest(typed_signature(child)) if family=='typed' and status=='eligible' else None}
def policy_error_count(metrics):
    value=metrics.get('policy_errors',[])
    if isinstance(value,list):return len(value)
    require(type(value) is int and value>=0,'invalid policy error counter')
    return value

def rejection_class(reason):
    if 'reflection' in reason:return 'reflection'
    if any(word in reason for word in ('unknown','reference','requires','observation ID')):return 'reference'
    if 'reachable' in reason:return 'unreachable'
    if any(word in reason for word in ('expired','late','stale')):return 'expired'
    if 'sensor period' in reason:return 'sensor_period'
    return 'other'
def validate_feedback(value,parent_hash,contract_revision):
    require(isinstance(value,dict) and value.get('schema')==1,'feedback schema')
    require(value.get('suite')=='TRAIN' and value.get('parent_sha256')==parent_hash,'TRAIN feedback parent binding')
    require(value.get('target_contract_revision')==contract_revision,'feedback target runtime mismatch')
    require(set(value)=={'schema','suite','parent_sha256','target_contract_revision','status','records','provenance'},'unexpected feedback fields')
    if value['status']=='unavailable_initial_seed':
        require(not value['records'] and not value['provenance'],'missing feedback must be explicit and empty')
        return value
    require(value['status']=='available' and len(value['records'])==4,'complete four-world feedback required')
    require(isinstance(value['provenance'],dict) and value['provenance'],'feedback provenance required')
    expected={'world','role','contract_revision','historical','valid_tasks','weighted_numerator','weighted_denominator',
              'requests','input_tokens','output_tokens','admitted_plans','rejected_plans','samples','delivered_evidence','rejection_counts'}
    require([r['role'] for r in value['records']]==list(ROLES),'feedback world roles')
    for r in value['records']:
        require(set(r) in (expected,expected|{'policy_error_requests'}),'unexpected feedback observation or field')
        require(isinstance(r['world'],str) and 0<len(r['world'])<=128,'bounded feedback world ID')
        require(isinstance(r['contract_revision'],str) and 0<len(r['contract_revision'])<=64,'feedback contract revision')
        require(type(r['historical']) is bool and r['historical']==(r['contract_revision']!=contract_revision),'historical feedback label')
        for key in set(r)-{'world','role','contract_revision','historical','rejection_counts'}:
            require(type(r[key]) is int and 0<=r[key]<=10**9,'bounded numeric feedback '+key)
        require(r['weighted_denominator']>0 and r['weighted_numerator']<=r['weighted_denominator'],'feedback score denominator')
        require(set(r['rejection_counts'])==set(REJECTION_CLASSES),'bounded rejection categories')
        require(all(type(n) is int and 0<=n<=10**9 for n in r['rejection_counts'].values()),'rejection count bounds')
    return value

class TrainingFeedbackStore:
    """Register sealed PanelEvaluator TRAIN results; all methods share this API.

    Register after each completed evaluation. Missing parents return explicit
    empty feedback only when allow_missing_seed is declared. Historical runtime
    contracts are opt-in, visible in every prompt, and prohibited by default.
    This loader verifies provenance, not the scientific truth of engine scores.
    """
    def __init__(self,contract_revision,*,historical_contracts=(),allow_missing_seed=False,initial_seed_hashes=()):
        require(isinstance(contract_revision,str) and contract_revision,'runtime contract required')
        self.contract_revision=contract_revision;self.historical_contracts=tuple(historical_contracts)
        self.allow_missing_seed=allow_missing_seed;self.initial_seed_hashes=frozenset(initial_seed_hashes);self._entries={}
        require(not allow_missing_seed or bool(self.initial_seed_hashes),
                'missing feedback requires registered initial seed hashes')
    def register(self,candidate_directory,job_directory):
        candidate=Path(candidate_directory).resolve();job=Path(job_directory).resolve()
        declaration=read(candidate/'candidate.json');spec=read(job/'spec.json');complete=read(job/'complete.json');result=read(job/'result.json');evaluation=read(candidate/'evaluation.json')
        require(spec['suite']=='TRAIN' and declaration['job']==spec,'only registered TRAIN results are feedback')
        parent_hash=digest(compile_genome(declaration['genome']))
        require(spec['genome_hash']==parent_hash and digest(spec)==job.name==complete['job_key']==result['job_key'],'feedback job/genome binding')
        require(complete['result_sha256']==file_digest(job/'result.json') and result['metrics']==evaluation,'feedback JobStore seal')
        require(result['outcome'] in ('completed','policy_failure') and result['attempt']==declaration['attempt'],'feedback recognized terminal outcome')
        require((result['outcome']=='policy_failure')==bool(result.get('policy_failure')),'feedback policy-failure classification differs')
        required={'candidate.json','partition/snapshot.json'}|{role+'/metrics.json' for role in ROLES}
        required|={str(stream_path(candidate/role,name).relative_to(candidate)) for role in ROLES for name in ('events','network_events')}
        required|={role+'/record_manifest.json' for role in ROLES if (candidate/role/'record_manifest.json').exists()}
        require(required<=set(evaluation['artifacts']),'feedback required artifact not sealed')
        for name,artifact in evaluation['artifacts'].items():
            p=(candidate/name).resolve();require(candidate in p.parents,'artifact escapes candidate directory')
            require(file_digest(p)==artifact['sha256'] and p.stat().st_size==artifact['bytes'],'feedback artifact checksum '+name)
        snapshot=read(candidate/'partition/snapshot.json');backend=snapshot['backend_contract']['backend']
        if backend.get('adapter')=='virtual_inference_v1':backend=backend['transport']
        source_revision=backend['revision']
        require(snapshot['genome_sha256']==parent_hash,'feedback snapshot parent')
        require(source_revision==self.contract_revision or source_revision in self.historical_contracts,'feedback runtime contract mismatch')
        records=[]
        for role in ROLES:
            metrics=read(candidate/role/'metrics.json')['ordinary_metrics'];events=rows(candidate/role/'events.jsonl');network=rows(candidate/role/'network_events.jsonl')
            require(metrics['status'] in ('completed','policy_failed') and metrics['unfinished_requests']==0 and not metrics['structural_violations'],'feedback episode not complete')
            if metrics['status']=='policy_failed':require(result['outcome']=='policy_failure' and policy_error_count(metrics)>0,'unclassified policy failure')
            counts=collections.Counter(e['kind'] for e in events);rejections=collections.Counter(rejection_class(e['reason']) for e in events if e['kind']=='plan_rejected')
            # Queue priority is the parent's declared fresh-evidence class. Count
            # actual delivered evidence messages, including peer deliveries.
            fresh=declaration['genome']['message_priorities'].index('fresh_evidence')+1
            evidence_ids={e['message'] for e in network if e['kind']=='message_queued' and e['priority']==fresh and e['sender'].startswith('h')}
            records.append({'world':declaration['configuration']['panel'][role],'role':role,'contract_revision':source_revision,'historical':source_revision!=self.contract_revision,
                'valid_tasks':metrics['valid_tasks'],'weighted_numerator':metrics['weighted_numerator'],'weighted_denominator':metrics['weighted_denominator'],
                'requests':metrics['model_requests'],'input_tokens':metrics['prompt_tokens'],'output_tokens':metrics['completion_tokens'],
                'admitted_plans':counts['plan_admitted'],'rejected_plans':counts['plan_rejected'],'samples':counts['observation'],
                'delivered_evidence':sum(e['kind']=='message_delivered' and e['message'] in evidence_ids for e in network),
                'rejection_counts':{key:rejections[key] for key in REJECTION_CLASSES},
                **({'policy_error_requests':policy_error_count(metrics)} if metrics['status']=='policy_failed' else {})})
        value={'schema':1,'suite':'TRAIN','parent_sha256':parent_hash,'target_contract_revision':self.contract_revision,'status':'available','records':records,
            'provenance':{'job_key':job.name,'job_result_sha256':file_digest(job/'result.json'),'evaluation_sha256':file_digest(candidate/'evaluation.json'),
                'source_commit':spec['source_commit'],'source_sha256':snapshot['source_sha256'],'candidate_directory':str(candidate),'job_directory':str(job),
                'artifact_sha256':{name:a['sha256'] for name,a in evaluation['artifacts'].items()}}}
        if result['outcome']=='policy_failure':value['provenance']['policy_failure']=result['policy_failure']
        validate_feedback(value,parent_hash,self.contract_revision)
        # First registration fixes this parent's feedback. Re-evaluation cannot
        # silently choose a more favorable outcome after seeing its mutations.
        if parent_hash in self._entries:require(self._entries[parent_hash]==value,'feedback already frozen for this parent')
        self._entries[parent_hash]=value
        return digest(value)
    def state_dict(self):
        return {'schema':1,'contract_revision':self.contract_revision,
                'historical_contracts':list(self.historical_contracts),'allow_missing_seed':self.allow_missing_seed,
                'initial_seed_hashes':sorted(self.initial_seed_hashes),
                'registrations':[{'parent_sha256':key,'feedback_sha256':digest(value),
                    'candidate_directory':value['provenance']['candidate_directory'],
                    'job_directory':value['provenance']['job_directory']} for key,value in sorted(self._entries.items())]}
    @classmethod
    def from_state(cls,state):
        require(state.get('schema')==1,'unsupported feedback checkpoint')
        store=cls(state['contract_revision'],historical_contracts=state['historical_contracts'],
                  allow_missing_seed=state['allow_missing_seed'],initial_seed_hashes=state['initial_seed_hashes'])
        for row in state['registrations']:
            observed=store.register(row['candidate_directory'],row['job_directory'])
            require(row['parent_sha256'] in store._entries and observed==row['feedback_sha256'],
                    'restored training feedback differs from checkpoint')
        return store
    def for_parent(self,parent):
        parent_hash=digest(parent)
        if parent_hash in self._entries:value=self._entries[parent_hash]
        else:
            require(self.allow_missing_seed and parent_hash in self.initial_seed_hashes,'no registered TRAIN feedback for parent')
            value={'schema':1,'suite':'TRAIN','parent_sha256':parent_hash,'target_contract_revision':self.contract_revision,
                'status':'unavailable_initial_seed','records':[],'provenance':{}}
        # A copied immutable payload prevents the caller changing this store.
        return validate_feedback(json.loads(canonical(value)),parent_hash,self.contract_revision)

def mutation_messages(parent,index,feedback,contract_revision):
    validate_feedback(feedback,digest(parent),contract_revision);family=family_for(index)
    allowed=', '.join(sorted(FAMILIES[family]))
    system=('You mutate a typed civilian sensing coordination genome, not runtime actions or code. Return one complete JSON genome. '
        'Make a real edit: an identical parent is a charged rejected proposal. This proposal family is '+family+'. '
        'Change at least one of '+allowed+'; preserve every other field exactly. You choose which permitted fields and their actual new values. '
        'Use bounded ordinary TRAIN outcomes as feedback; historical contract labels are not current-policy measurements. '
        'Do not infer held-out results or invent measurements. Preserve physical sensor counts, immutable tools, permissions and genome version. '
        'Typed triggers select existing events; memory changes private retrieval order/limit; priorities must remain a complete permutation. '
        'Merely reordering trigger names or memory clauses is rejected because it changes no executable setting. '
        'At most4 roles,8 triggers, exactly3 memory clauses; observation/task limits0..24, assertion limit0..8. '
        'The complete genome must fit1024 tokenizer tokens. No explanation outside JSON. No loops, tools, code or observation records may be added.')
    compact={'status':feedback['status'],'target_contract_revision':feedback['target_contract_revision'],'records':feedback['records']}
    return [{'role':'system','content':system},{'role':'user','content':canonical({'parent':parent,'proposal_index':index,'family':family,'training_feedback':compact,'feedback_sha256':digest(feedback)})}]

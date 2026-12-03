"""Private evidence selection for the separately declared memory study.

All scoring is structural and local. No hidden measurement truth, future fault,
other agent's store, or evaluator completion flag is an input. The set objective
is exact within a declared bounded candidate pool and record cap, before the
unchanged final prompt-token projection. It is not a physical-success guarantee.
"""
from copy import deepcopy
from dataclasses import asdict
from itertools import combinations
import math,time
from .engine import Engine
from .schema import digest

ARMS=('current','no_retrieval','greedy_coverage','evidence_sets')
CANDIDATE_CAP=12
OBSERVATION_CAP=8


def eligible(record,task,now):
    return (task['release']<=record['acquired']<=now<=task['deadline']
            and now-record['acquired']<=task['max_age']+1e-9
            and record['modality']==task['modality']
            and math.dist((record['x'],record['y']),(task['x'],task['y']))<=2)


def support(records,tasks,now):
    """Checkable structural witnesses; accuracy and delivery remain unproved."""
    result=[]
    for task in tasks:
        sensors={}
        for record in records:
            if eligible(record,task,now):sensors.setdefault(record['sensor'],[]).append(record['id'])
        result.append({'task':task['id'],'required_sources':task['sources'],
                       'sensor_records':{k:sorted(v) for k,v in sorted(sensors.items())},
                       'complete':len(sensors)>=task['sources'],'weight':task['weight']})
    return result


def objective(records,tasks,now):
    witnesses=support(records,tasks,now)
    denominator=math.lcm(*(t['sources'] for t in tasks)) if tasks else 1
    complete=sum(w['weight'] for w in witnesses if w['complete'])
    partial=sum(w['weight']*min(w['required_sources'],len(w['sensor_records']))
                *(denominator//w['required_sources']) for w in witnesses)
    return complete,partial


def candidate_pool(records,tasks,now,cap=CANDIDATE_CAP):
    # Collapse only structurally equivalent records from the same sensor.
    # Keeping the newest does not assert it is more accurate.
    groups={}
    for record in records:
        signature=tuple(t['id'] for t in tasks if eligible(record,t,now))
        if not signature:continue
        key=(record['sensor'],signature);old=groups.get(key)
        if old is None or (-record['acquired'],record['id'])<(-old['acquired'],old['id']):groups[key]=record
    pool=list(groups.values())
    def key(record):
        matches=[t for t in tasks if eligible(record,t,now)]
        return (min(t['deadline'] for t in matches),-sum(t['weight'] for t in matches),-record['acquired'],record['sensor'],record['id'])
    pool.sort(key=key)
    return pool[:cap],{'eligible_equivalence_classes':len(pool),'candidate_pool_truncated':len(pool)>cap,
                      'eligible_input_records':sum(any(eligible(o,t,now) for t in tasks) for o in records)}


def select_records(pool,tasks,now,arm,limit=OBSERVATION_CAP):
    if arm not in ('greedy_coverage','evidence_sets'):raise ValueError('unknown optimizing arm')
    if not pool or not tasks:return []
    if arm=='greedy_coverage':
        selected=[];remaining=list(pool)
        while remaining and len(selected)<limit:
            old=objective(selected,tasks,now)
            def rank(o):
                score=objective(selected+[o],tasks,now)
                return (-(score[1]-old[1]),-(score[0]-old[0]),-o['acquired'],o['id'])
            best=min(remaining,key=rank)
            if objective(selected+[best],tasks,now)[1]<=old[1]:break
            selected.append(best);remaining.remove(best)
        return sorted(selected,key=lambda o:o['id'])
    # Enumerating at most 2^12 subsets makes the exact joint objective explicit.
    # Integer partial coverage avoids floating-point tie decisions.
    best_key=None;best=[]
    for n in range(min(limit,len(pool))+1):
        for subset in combinations(pool,n):
            complete,partial=objective(subset,tasks,now)
            ids=tuple(sorted(o['id'] for o in subset));key=(-complete,-partial,n,ids)
            if best_key is None or key<best_key:best_key=key;best=list(subset)
    return sorted(best,key=lambda o:o['id'])


def transform(view,available,arm,limit=OBSERVATION_CAP,cap=CANDIDATE_CAP):
    if arm not in ARMS:raise ValueError('unknown memory arm')
    if len({o['id'] for o in available})!=len(available):raise ValueError('duplicate private observation identity')
    value=deepcopy(view);tasks=[t for t in view['tasks'] if t['release']<=view['time']<=t['deadline']]
    pool,info=candidate_pool(available,tasks,view['time'],cap)
    if arm=='no_retrieval':value.update(observations=[],assertions=[],sent=[])
    elif arm in ('greedy_coverage','evidence_sets'):value['observations']=deepcopy(select_records(pool,tasks,view['time'],arm,limit))
    available_by_id={o['id']:o for o in available}
    if any(available_by_id.get(o['id'])!=o for o in value['observations']):raise AssertionError('selector fabricated or changed private evidence')
    if len(value['observations'])>limit:raise AssertionError('memory record budget')
    receipt={'schema':'gprme.evidence_memory_selection.v1','arm':arm,'time':view['time'],
             'input_view_sha256':digest(view),'available_observations':deepcopy(available),'tasks':deepcopy(tasks),
             'candidate_ids':[o['id'] for o in pool],'selected_ids':[o['id'] for o in value['observations']],
             'pre_projection_support':support(value['observations'],tasks,view['time']),
             'baseline_support':support(view['observations'],tasks,view['time']),
             'candidate_support':support(pool,tasks,view['time']),**info,
             'limit':limit,'candidate_cap':cap,'raw_private_stores_unchanged':True,
             'scope':'Structural current-time support only, before shared token projection; no accuracy or future-delivery claim.'}
    return value,receipt


class EvidenceMemoryEngine(Engine):
    def __init__(self,*args,memory_arm,**kwargs):
        if memory_arm not in ARMS:raise ValueError('unknown memory arm')
        self.memory_arm=memory_arm
        super().__init__(*args,**kwargs)
        if self.runtime_policy.memory['observations']['limit']!=OBSERVATION_CAP:
            raise ValueError('declared common observation cap differs')

    def actor_context(self,agent,*,apply_budget=True):
        base=super().actor_context(agent,apply_budget=False)
        # Trigger detection remains the unchanged full private-store operation.
        if not apply_budget:return base
        started=time.perf_counter()
        available=[asdict(o) for _,o in sorted(agent.observations.items())]
        view,receipt=transform(base,available,self.memory_arm)
        if self.context_token_counter is not None:
            view,projection=self.runtime_policy.project_context(view,self.context_token_counter,prompt_cap=3904)
            self.emit('context_projected',agent=agent.id,receipt=projection,contract_id=self.context_counter_id)
            receipt['projection']=projection
        receipt['final_support']=support(view['observations'],receipt['tasks'],self.now)
        receipt['final_ids']=[o['id'] for o in view['observations']]
        receipt['output_context_sha256']=digest(view)
        receipt['selector_wall_seconds']=time.perf_counter()-started
        self.emit('memory_selection',agent=agent.id,receipt=receipt)
        return view

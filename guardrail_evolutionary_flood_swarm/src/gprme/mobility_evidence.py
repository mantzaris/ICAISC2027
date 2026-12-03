"""Truthful local mobility interface; original physics/actions remain unchanged."""
from copy import deepcopy
from dataclasses import asdict
import time
from .execution_evidence import ExecutionEvidenceEngine as OriginalEngine, minimal_certificate, complete_mask
from .evidence_resilience import EvidenceResilienceEngine, select_view
from .evidence_memory import support, objective
from .schema import digest

# Constants are the unchanged CPU controller/primitive limits, not inferred from
# initial velocity. The independent auditor verifies the actual motion traces.
MOTION_LIMITS={'speed_limit_m_s':0.5,'acceleration_limit_m_s2':0.25,
    'turn_rate_limit_rad_s':1.0,'body_radius_m':0.25,'minimum_center_separation_m':0.5,
    'move_arrival_radius_m':0.25,'sensing_radius_m':2.0,'sample_period_s':1.0}

class ExecutionEvidenceEngine(OriginalEngine):
    def actor_context(self,agent,*,apply_budget=True):
        base=EvidenceResilienceEngine.actor_context(self,agent,apply_budget=False)
        body=self.hosts[agent.host]
        base['host']['mobility']={**MOTION_LIMITS,'current_speed_m_s':body.speed}
        if not apply_budget:return base
        start=time.perf_counter();available=[asdict(o) for _,o in sorted(agent.observations.items())]
        value,r=select_view(base,available,'evidence_sets',self.record_cap)
        joint=deepcopy(value['observations']);tasks=r['tasks'];at=self.now
        if self.selector=='minimal_certificate':value['observations']=minimal_certificate(joint,tasks,at)
        r.update(arm=self.selector,joint_ids=[o['id'] for o in joint],
                 joint_complete_mask=list(complete_mask(joint,tasks,at)),
                 selected_ids=[o['id'] for o in value['observations']],
                 selected_support=support(value['observations'],tasks,at),
                 joint_objective=objective(joint,tasks,at),selected_objective=objective(value['observations'],tasks,at))
        if self.context_token_counter is not None:
            value,projection=self.runtime_policy.project_context(value,self.context_token_counter,3904)
            r['projection']=projection
        r['final_ids']=[o['id'] for o in value['observations']]
        r['final_support']=support(value['observations'],tasks,at)
        r['output_context_sha256']=digest(value);r['selector_wall_seconds']=time.perf_counter()-start
        self.emit('resilience_selection',agent=agent.id,receipt=r)
        return value


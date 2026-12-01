"""Prospective, local-information conventional and generation-replacement policies.

Every choice reads the same actor projection as generation. No evaluator state,
future releases, completion flags, or other actors' memories enter these policies.
"""
from dataclasses import dataclass, asdict
import math
from .schema import plan, PLAN_SAMPLE_HANDLE


@dataclass(frozen=True)
class ClassicalConfig:
    allocation: str = 'distance_priority'
    priority_power: float = 1.
    freshness_reserve: float = 2.
    sample_refresh: float = 5.
    relay_progress: float = .5
    plan_ttl: float = 40.
    assignment_spread: float = 0.

    def __post_init__(self):
        if self.allocation not in ('distance_priority', 'deadline', 'slack'):
            raise ValueError('unknown allocation rule')
        if any(not math.isfinite(v) or v < 0 for k, v in asdict(self).items()
               if k != 'allocation') or self.plan_ttl <= 0:
            raise ValueError('finite nonnegative classical parameters required')


class TunableClassical:
    name = 'CLASSICAL'
    generative = False

    def __init__(self, config=None):
        self.config = config or ClassicalConfig()

    def decide(self, c):
        p = self.config
        now, pos = c['time'], c['host']['position']
        own = 's' + c['host']['id'][1:]
        tasks = [t for t in c['tasks'] if now < t['deadline']]
        observations = c['observations']
        for t in sorted(tasks, key=lambda x: (-x['weight'], x['deadline'], x['id'])):
            ids = [o['id'] for o in observations
                   if o['acquired'] >= t['release']
                   and now-o['acquired'] <= t['max_age']-p.freshness_reserve
                   and o['modality'] == t['modality']
                   and math.dist((o['x'], o['y']), (t['x'], t['y'])) <= 2]
            if not ids:
                continue
            gateway = c['map']['gateways'][t['gateway']]
            peers = [n for n in c['neighbors'] if n['id'] == t['gateway'] or
                     (n['id'].startswith('h') and math.dist(n['position'], gateway)
                      < math.dist(pos, gateway)-p.relay_progress)]
            for n in sorted(peers, key=lambda x: (math.dist(x['position'], gateway), x['id'])):
                unsent = [oid for oid in ids if f'{n["id"]}:{oid}' not in c['sent']]
                if unsent:
                    return plan(now, ('transmit', [n['id'], *unsent[:7]]), ttl=5)
            if not peers and math.dist(pos, gateway) > 10:
                return plan(now, ('move', list(gateway)), ttl=p.plan_ttl)
        feasible = [t for t in tasks if now+math.dist(pos, (t['x'], t['y']))/.5 < t['deadline']]
        needed = [t for t in feasible if not any(o['sensor'] == own and o['acquired'] >= t['release']
                  and now-o['acquired'] < p.sample_refresh and o['modality'] == t['modality']
                  and math.dist((o['x'], o['y']), (t['x'], t['y'])) <= 2 for o in observations)]
        if needed:
            def key(t):
                distance = math.dist(pos, (t['x'], t['y']))
                # Visible physical hosts only; no global allocation oracle.
                closer = sum(n['id'].startswith('h') and math.dist(n['position'], (t['x'],t['y'])) < distance
                             for n in c['neighbors'])
                spread = p.assignment_spread*max(0, closer-t['sources']+1)
                value = distance/(t['weight']**p.priority_power)+spread
                if p.allocation == 'deadline': value = t['deadline']+spread
                elif p.allocation == 'slack': value = t['deadline']-now-distance/.5+spread
                return value, t['deadline'], t['id']
            target = min(needed, key=key)
            if math.dist(pos, (target['x'],target['y'])) <= 1.7:
                return plan(now, ('sample', []), ttl=5)
            return plan(now, ('move', [target['x'],target['y']]), ('sample', []), ttl=p.plan_ttl)
        return plan(now, ('wait', []), ttl=2)


class TemplateInterpreter(TunableClassical):
    """Explicit deterministic replacement, never labeled a generative controller.

    RuntimePolicy still supplies selected-genome memory and trigger semantics.
    This interpreter replaces only plan composition. Actual and delay-matched
    wrappers use identical choices; tuning is charged to development.
    """
    name = 'DETERMINISTIC_GENERATION_REPLACEMENT'

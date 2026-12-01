"""Local conventional controller; not a tuned confirmatory baseline yet."""
import math
from .schema import plan


class ClassicalController:
    name = 'CLASSICAL_DEVELOPMENT'
    generative = False

    def decide(self, c):
        now=c['time']; pos=c['host']['position']; host=c['host']['id']
        obs={x['id']:x for x in c['observations']}
        tasks=[t for t in c['tasks'] if now<t['deadline']]
        # Report fresh evidence through direct gateway or a closer reachable relay.
        for task in sorted(tasks,key=lambda t:(-t['weight'],t['deadline'],t['id'])):
            ids=[oid for oid,o in obs.items() if o['acquired']>=task['release'] and now-o['acquired']<=task['max_age']-2 and math.dist((o['x'],o['y']),(task['x'],task['y']))<=2]
            if ids:
                gateway=c['map']['gateways'][task['gateway']]
                choices=[p for p in c['neighbors'] if p['id']==task['gateway'] or (p['id'].startswith('h') and math.dist(p['position'],gateway)<math.dist(pos,gateway)-.5)]
                if choices:
                    peer=min(choices,key=lambda p:(math.dist(p['position'],gateway),p['id']))
                    unsent=[i for i in ids if f'{peer["id"]}:{i}' not in c['sent']]
                    if unsent:
                        return plan(now,('transmit',[peer['id'],*unsent[:7]]),ttl=5)
                elif math.dist(pos,gateway)>10:
                    return plan(now,('move',gateway),ttl=20)
        # Earliest feasible high-priority task. Deterministic local allocation tie
        # includes host identity; no global completion or hidden task list.
        feasible=[t for t in tasks if now+math.dist(pos,(t['x'],t['y']))/.5<t['deadline']]
        if feasible:
            own='s'+host[1:]
            needs=[t for t in feasible if not any(o['sensor']==own and o['acquired']>=t['release'] and now-o['acquired']<5 and math.dist((o['x'],o['y']),(t['x'],t['y']))<=2 for o in obs.values())]
            if needs:
                target=min(needs,key=lambda t:(math.dist(pos,(t['x'],t['y']))/t['weight'],t['deadline'],t['id']))
                if math.dist(pos,(target['x'],target['y']))<=1.7:
                    return plan(now,('sample',[]),ttl=5)
                return plan(now,('move',[target['x'],target['y']]),('sample',[]),ttl=25)
        return plan(now,('wait',[]),ttl=2)

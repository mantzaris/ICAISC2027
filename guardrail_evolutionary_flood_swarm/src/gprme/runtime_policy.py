"""Pure local executable genome selections, shared by every actor backend."""
from dataclasses import asdict
import math
from .schema import compile_genome, canonical, digest
import copy


class RuntimePolicy:
    def __init__(self, genome):
        self.genome = compile_genome(genome)
        self.memory = {clause['store']: clause for clause in self.genome['memory']}
        self.triggers = frozenset(self.genome['triggers'])
        self.priorities = {name: index + 1 for index, name in enumerate(self.genome['message_priorities'])}

    def enabled(self, trigger):
        # Every actor is initialized once; startup is a shared execution rule.
        return trigger == 'startup' or trigger in self.triggers

    def select(self, agent, position, now):
        # Never inspect World, another actor, hidden truth or evaluator completion.
        tasks = [t for t in agent.tasks.values() if t.deadline >= now]
        clause = self.memory['tasks']
        keys = {'deadline': lambda t: (t.deadline, t.id),
                'weight': lambda t: (-t.weight, t.deadline, t.id),
                'nearest': lambda t: (math.dist(position, (t.x, t.y)), t.deadline, t.id)}
        selected_tasks = sorted(tasks, key=keys[clause['order']])[:clause['limit']]
        observations = sorted(agent.observations.values(), key=lambda o: (-o.acquired, o.id))
        clause = self.memory['observations']
        if clause['order'] == 'task_relevant':
            def relevance(o):
                eligible = [t for t in tasks if t.release <= o.acquired <= now
                            and now - o.acquired <= t.max_age and o.modality == t.modality
                            and math.dist((o.x, o.y), (t.x, t.y)) <= 2]
                return (-max((t.weight for t in eligible), default=0), -o.acquired, o.id)
            observations.sort(key=relevance)
        elif clause['order'] == 'source_diverse':
            # First most-recent record from every distinct physical sensor,
            # then a second from each, etc. No identity is synthesized or edited.
            ranks = {}; ranked = []
            for o in observations:
                rank = ranks.get(o.sensor, 0); ranks[o.sensor] = rank + 1
                ranked.append((rank, -o.acquired, o.id, o))
            observations = [row[3] for row in sorted(ranked, key=lambda row: row[:3])]
        observations = observations[:clause['limit']]
        count = self.memory['assertions']['limit']
        assertions = agent.assertions[-count:] if count else []
        return {'tasks': [asdict(t) for t in selected_tasks],
                'observations': [asdict(o) for o in observations],
                'assertions': assertions}

    def message_priority(self, kind):
        category = {'evidence': 'fresh_evidence', 'request': 'corroboration', 'tasks': 'task'}.get(kind)
        # Credit-control messages use a fixed common service class. Evolution
        # cannot promote data above control or change bandwidth/queue capacity.
        return self.priorities[category] if category else 0


    def project_context(self, context, token_counter, prompt_cap=3904):
        """Explicit whole-record projection; raw stores and strings stay intact.

        Selected record order is already genome-controlled. Receipts and old
        assertions go first, then low-priority observation/task tails. Preserve
        one task and one observation until other records are exhausted. Every
        backend uses this same projection before it receives actor_context.
        """
        view=copy.deepcopy(context)
        before=token_counter(view);count=before;removed=[]
        while count>prompt_cap:
            if view.get('sent'):store,index='sent',-1
            elif view.get('assertions'):store,index='assertions',0
            else:
                choices=[store for store in ('observations','tasks') if len(view.get(store,[]))>1]
                if not choices:choices=[store for store in ('observations','tasks') if view.get(store)]
                if not choices:
                    raise ValueError('bare actor context exceeds shared prompt token budget')
                # Deterministic largest tail first; neither action utility nor
                # hidden world state is consulted. Tie order is stable.
                store=max(choices,key=lambda key:(len(canonical(view[key][-1]).encode()),key=='observations'))
                index=-1
            value=view[store].pop(index)
            identifier=value.get('id') if isinstance(value,dict) else value
            removed.append({'store':store,'id':identifier,'record_sha256':digest(value)})
            count=token_counter(view)
        return view,{'contract_id':token_counter.contract_id,'before_tokens':before,'after_tokens':count,
            'prompt_cap':prompt_cap,'removed_records':removed,'raw_private_stores_retained':True,
            'projected_context_sha256':digest(view)}

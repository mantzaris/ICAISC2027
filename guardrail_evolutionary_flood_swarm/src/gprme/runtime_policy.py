"""Pure local executable genome selections, shared by every actor backend."""
from dataclasses import asdict
import math
from .schema import compile_genome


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

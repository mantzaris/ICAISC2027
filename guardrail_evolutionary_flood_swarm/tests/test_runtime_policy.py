"""Causal tests for compiled genome mechanisms, never performance evidence."""
from concurrent.futures import Future
from copy import deepcopy
import unittest
from gprme.engine import Engine
from gprme.network import Network
from gprme.runtime_policy import RuntimePolicy
from gprme.schema import (DEFAULT_GENOME, Observation, Task, compile_genome,
                          canonical, migrate_legacy_genome, plan)
from gprme.serving import Completion, FixtureBackend
from gprme.world import World, Body


def world():
    return World(831, [Body('h0',4,20)], [Task('unreleased',100,120,4,20)],
                 horizon=130,gateways={'g0':(5,20)},obstacles=(),loss=0,delay=(.1,.1))


def genome(**changes):
    g=deepcopy(DEFAULT_GENOME); g.update(changes); return g


class PendingBackend:
    name='PENDING_FIXTURE'; generative=False; delay=0
    def __init__(self): self.calls=[]; self.futures=[]
    def submit(self,context,request_id):
        self.calls.append((request_id,deepcopy(context)))
        f=Future(); self.futures.append(f); return f
    def close(self):
        for f in self.futures:
            if not f.done(): f.set_result(Completion(canonical(plan(0,('wait',[])))))


class RuntimePolicyTests(unittest.TestCase):
    def engine(self,g=None,backend=None):
        e=Engine(world(),backend or FixtureBackend(lambda c:plan(c['time'],('wait',[]))),genome=g)
        self.addCleanup(e.close); return e

    def test_compile_rejects_inert_and_ambiguous_rules(self):
        for g in [genome(version=1),genome(triggers=['read_global_truth']),
                  genome(memory=['prefer relevant records']),
                  genome(message_priorities=['task','task','corroboration']),
                  genome(triggers=['new_task','new_task'])]:
            with self.subTest(g=g), self.assertRaises(ValueError): compile_genome(g)
        g=genome(); g['memory'][0]['limit']=True
        with self.assertRaises(ValueError): compile_genome(g)
        g=genome(); g['memory'][1]=deepcopy(g['memory'][0])
        with self.assertRaises(ValueError): compile_genome(g)

    def test_legacy_migration_is_explicit_and_preserves_source(self):
        old=genome(version=1,memory=['Keep original observation IDs, acquisition times, and source sensor identities.'])
        before=canonical(old); migrated=migrate_legacy_genome(old)
        self.assertEqual(canonical(old),before)
        self.assertEqual(migrated['version'],2)
        old['memory']=['use future test outcomes']
        with self.assertRaises(ValueError): migrate_legacy_genome(old)

    def test_memory_rules_change_retrieval_without_changing_evidence(self):
        e=self.engine(); a=e.agents['a0']; e.now=10
        a.tasks={'near':Task('near',0,50,4,20,weight=1),
                 'urgent':Task('urgent',0,20,20,20,weight=3)}
        records=[Observation('new','s0','h0',9,4,20,.1),
                 Observation('urgent-proof','s1','h1',8,20,20,.5),
                 Observation('newer-s0','s0','h0',10,8,20,.2)]
        a.observations={o.id:o for o in records}
        a.assertions=[{'type':'peer_assertion','content':'private peer statement'}]
        g=genome(); g['memory'][0].update(order='task_relevant',limit=1)
        g['memory'][1].update(order='weight',limit=1)
        e.runtime_policy=RuntimePolicy(g)
        relevant=e.actor_context(a)
        self.assertEqual([o['id'] for o in relevant['observations']],['urgent-proof'])
        self.assertEqual([t['id'] for t in relevant['tasks']],['urgent'])
        g['memory'][0].update(order='source_diverse',limit=2)
        g['memory'][1].update(order='nearest',limit=1)
        e.runtime_policy=RuntimePolicy(g); diverse=e.actor_context(a)
        self.assertEqual({o['sensor'] for o in diverse['observations']},{'s0','s1'})
        self.assertEqual([t['id'] for t in diverse['tasks']],['near'])
        self.assertEqual(list(a.observations.values()),records)
        diverse['observations'][0]['sensor']='fabricated'
        self.assertEqual(list(a.observations.values()),records)

    def test_zero_memory_selection_keeps_private_raw_store(self):
        g=genome()
        for clause in g['memory']: clause['limit']=0
        e=self.engine(g); a=e.agents['a0']
        a.observations['private']=Observation('private','s0','h0',0,4,20,.1)
        a.assertions.append({'type':'peer_assertion','content':'private'})
        a.tasks['known']=Task('known',0,20,4,20)
        context=e.actor_context(a)
        self.assertEqual((context['observations'],context['tasks'],context['assertions']),([],[],[]))
        self.assertEqual(len(a.observations),1)

    def test_disabling_plan_done_changes_actual_request_schedule(self):
        e=self.engine(genome(triggers=['new_task']))
        for _ in range(50): e.step()
        self.assertEqual(e.requests,1)  # Common startup, then no evolved trigger.
        self.assertTrue(any(r['kind']=='trigger_suppressed' and r['reason']=='disabled_by_genome'
                            and r['triggers']==['plan_done'] for r in e.events))
        enabled=self.engine(genome(triggers=['plan_done']))
        for _ in range(50): enabled.step()
        self.assertEqual(enabled.requests,3)

    def test_new_task_trigger_fires_even_when_retrieval_limit_is_zero(self):
        g=genome(triggers=['new_task']); g['memory'][1]['limit']=0
        e=self.engine(g)
        for _ in range(21): e.step()
        e.agents['a0'].tasks['delivered']=Task('delivered',0,20,4,20)
        e.step()
        self.assertEqual(e.requests,2)
        submission=[x for x in e.events if x['kind']=='request_submitted'][-1]
        self.assertEqual(set(submission['triggers']),{'new_task'})
        self.assertEqual(e.actor_context(e.agents['a0'])['tasks'],[])

    def test_pending_events_coalesce_without_free_parallel_inference(self):
        backend=PendingBackend(); e=self.engine(genome(triggers=['new_task']),backend)
        e.step()
        e.agents['a0'].tasks['first']=Task('first',0,30,4,20)
        e.step()
        e.agents['a0'].tasks['second']=Task('second',0,30,4,20)
        for _ in range(22): e.step()
        self.assertEqual(e.requests,1)
        self.assertEqual(list(e.agents['a0'].pending_triggers),['new_task'])
        backend.futures[0].set_result(Completion(canonical(plan(0,('wait',[])))))
        e.step()
        self.assertEqual(e.requests,2)
        self.assertEqual(len(backend.calls[-1][1]['tasks']),2)
        blocked=[r for r in e.events if r['kind']=='trigger_suppressed' and r['reason']=='request_pending']
        self.assertEqual(len(blocked),1)

    def test_debounce_and_budget_suppress_but_keep_trigger_evidence(self):
        backend=PendingBackend(); e=self.engine(genome(triggers=['new_task']),backend)
        e.step(); a=e.agents['a0']
        backend.futures[0].set_result(Completion(canonical(plan(0,('wait',[])))))
        a.tasks['task']=Task('task',0,30,4,20); e.step()
        self.assertEqual(e.requests,1)
        self.assertTrue(any(r.get('reason')=='two_second_debounce' for r in e.events))
        # Fixture toggles admission bookkeeping only; it never represents a live model.
        backend.generative=True; e.requests=e.request_cap
        for _ in range(21): e.step()
        self.assertIn('new_task',a.pending_triggers)
        self.assertTrue(any(r.get('reason')=='request_budget_exhausted' for r in e.events))
        self.assertEqual(len(backend.calls),1)

    def test_first_role_and_contact_events_follow_local_genome(self):
        e=self.engine(genome(roles=['relay'],triggers=['contact_change']))
        self.assertEqual(e.agents['a0'].role,'relay')
        e.step()
        e.world.gateways['g0']=(30,20)
        for _ in range(21): e.step()
        self.assertEqual(e.requests,2)
        self.assertTrue(any('contact_change' in row.get('triggers',{}) for row in e.events if row['kind']=='request_submitted'))

    def test_message_order_changes_without_changing_bytes_or_payload(self):
        def sent(g):
            e=self.engine(g)
            a=e._queue('h0','g0',{'kind':'request','task':Task('request',0,10,4,20)},10)
            b=e._queue('h0','g0',{'kind':'evidence','observations':[]},10)
            return e,a,b
        normal,a,b=sent(genome())
        reverse,c,d=sent(genome(message_priorities=['corroboration','task','fresh_evidence']))
        self.assertEqual(normal.network.queues['h0'][0].message,b)
        self.assertEqual(reverse.network.queues['h0'][0].message,c)
        def by_kind(e):
            return {p.payload['kind']:(p.size,canonical(p.payload['kind'])) for p in e.network.queues['h0']}
        self.assertEqual(by_kind(normal),by_kind(reverse))
        self.assertEqual(normal.network.bandwidth,reverse.network.bandwidth)

    def test_recent_receipts_are_bounded_private_and_stably_ordered(self):
        e=self.engine(); a=e.agents['a0']; e.now=10
        a.sent={f'h1:o{i:02}':9. for i in range(40)}
        a.sent.update({'h1:expired':5.,'h1:future':10.1,'h1:newest':9.9})
        before=deepcopy(a.sent)
        selected=e.actor_context(a)['sent']
        self.assertEqual(len(selected),32)
        self.assertEqual(selected[0],'h1:newest')
        self.assertEqual(selected[1:],[f'h1:o{i:02}' for i in range(31)])
        self.assertNotIn('h1:expired',selected)
        self.assertNotIn('h1:future',selected)
        self.assertEqual(a.sent,before)  # Private evidence history is not erased.
        a.sent=dict(reversed(list(a.sent.items())))
        self.assertEqual(e.actor_context(a)['sent'],selected)
        selected.clear()
        self.assertEqual(a.sent,before)

    def test_network_priorities_are_stable_bounded_and_nonretroactive(self):
        n=Network(world(),bandwidth=2048); positions={'h0':(4,20),'g0':(5,20)}
        first=n.send('h0','g0',{'kind':'a'},0,10,priority=2)
        second=n.send('h0','g0',{'kind':'b'},0,10,priority=2)
        self.assertEqual([p.message for p in n.queues['h0']],[first,second])
        n.tick(.1,positions); inflight=list(n.inflight)
        n.send('h0','g0',{'kind':'urgent'},.1,10,priority=1)
        self.assertEqual(n.inflight,inflight)
        for invalid in (-1,4,True):
            with self.assertRaises(ValueError): n.send('h0','g0',{},0,10,priority=invalid)


if __name__=='__main__': unittest.main()

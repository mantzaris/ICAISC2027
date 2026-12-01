"""Trust-boundary tests for plan-local physical sampling return references."""
from concurrent.futures import Future
from copy import deepcopy
import unittest
from gprme.engine import Engine
from gprme.schema import DEFAULT_GENOME, Task, canonical, plan, InvalidPlan
from gprme.serving import Completion, FixtureBackend
from gprme.world import World, Body


def local_world(bodies=1):
    return World(811,[Body(f'h{i}',4+i,20) for i in range(bodies)],
                 [Task('later',10,20,4,20)],horizon=2,
                 gateways={'g0':(5,20)},obstacles=(),loss=0,delay=(.1,.1))


class PlanSampleHandleTests(unittest.TestCase):
    def engine(self,bodies=1):
        genome=deepcopy(DEFAULT_GENOME);genome['triggers']=['contact_change']
        e=Engine(local_world(bodies),FixtureBackend(lambda c:plan(c['time'],('wait',[]))),genome=genome)
        for agent in e.agents.values(): agent.pending_triggers.clear()
        self.addCleanup(e.close);return e

    def admit(self,e,agent,*steps):
        proposal=plan(e.now,*steps)
        f=Future();f.set_result(Completion(canonical(proposal)))
        agent.pending=f;agent.request_id='fixture-admission';agent.ready=0
        e.step()
        return proposal

    def test_sample_inspect_transmit_uses_new_trusted_observation_without_second_decision(self):
        e=self.engine();a=e.agents['a0']
        original=self.admit(e,a,('sample',[]),('inspect',['$sample']),('transmit',['g0','$sample']))
        observation=next(iter(a.observations.values()))
        self.assertEqual(a.plan_sample['observation'],observation.id)
        for _ in range(8):e.step()
        self.assertEqual(e.requests,0)  # Injected one model-shaped completion, no new decision.
        self.assertEqual(e.gateway_observations['g0'],{observation.id:observation})
        self.assertEqual(observation.sensor,'s0')
        self.assertEqual(len(e.observation_registry),1)
        self.assertIsNone(a.plan_sample)
        self.assertIsNone(a.plan)
        admitted=next(row for row in e.events if row['kind']=='plan_admitted')
        self.assertEqual(admitted['plan'],original)
        bound=next(row for row in e.events if row['kind']=='plan_sample_bound')
        self.assertEqual(bound['observation'],observation.id)
        self.assertEqual(bound['generation'],admitted['generation'])
        self.assertEqual(bound['time'],observation.acquired)
        self.assertEqual(admitted['plan']['steps'][2]['args'],['g0','$sample'])
        resolved=[row for row in e.events if row['kind']=='plan_reference_resolved']
        self.assertEqual(len(resolved),2)
        self.assertTrue(all(row['observation']==observation.id and row['sensor']=='s0' for row in resolved))
        self.assertTrue(all(row['time']>observation.acquired for row in resolved))
        delivered=next(row for row in e.network.events if row['kind']=='message_delivered')
        self.assertGreater(delivered['time'],observation.acquired)

    def test_unresolved_handle_cannot_inspect_or_transmit(self):
        for operation,args in [('inspect',['$sample']),('transmit',['g0','$sample'])]:
            with self.subTest(operation=operation):
                e=self.engine();a=e.agents['a0'];self.admit(e,a,(operation,args))
                self.assertEqual(e.rejections,1)
                self.assertEqual(e.network.bytes_sent,0)
                self.assertEqual(e.observation_registry,{})
                self.assertIsNone(a.plan_sample)

    def test_other_actor_binding_is_rejected_even_if_observation_received(self):
        e=self.engine(2);a,b=e.agents['a0'],e.agents['a1']
        self.admit(e,a,('sample',[]),('move',[10,20]))
        observation=next(iter(a.observations.values()));binding=deepcopy(a.plan_sample)
        self.admit(e,b,('move',[12,20]))
        b.observations[observation.id]=observation;b.plan_sample=binding
        self.assertEqual(b.plan_generation,binding['generation'])
        with self.assertRaisesRegex(InvalidPlan,'foreign'):
            e._primitive(b,{'op':'inspect','args':['$sample']})

    def test_previous_plan_handle_does_not_survive_replacement(self):
        e=self.engine();a=e.agents['a0']
        self.admit(e,a,('sample',[]),('move',[10,20]))
        old=deepcopy(a.plan_sample)
        self.admit(e,a,('move',[11,20]))
        self.assertIsNone(a.plan_sample)
        self.assertGreater(a.plan_generation,old['generation'])
        a.plan_sample=old
        with self.assertRaisesRegex(InvalidPlan,'unresolved'):
            e._primitive(a,{'op':'inspect','args':['$sample']})

    def test_completion_rejection_and_retirement_clear_binding(self):
        e=self.engine();a=e.agents['a0']
        self.admit(e,a,('sample',[]))
        self.assertIsNone(a.plan_sample)
        e.now=1.1;e.tick_index=11
        self.admit(e,a,('sample',[]),('transmit',['unavailable-peer','$sample']))
        self.assertIsNotNone(a.plan_sample)
        e.step();self.assertIsNone(a.plan_sample);self.assertGreater(e.rejections,0)
        e.now=2.2;e.tick_index=22
        self.admit(e,a,('sample',[]),('retire',[]))
        self.assertIsNotNone(a.plan_sample)
        e.step();self.assertFalse(a.alive);self.assertIsNone(a.plan_sample)

    def test_precondition_peer_and_task_fields_do_not_resolve_sample_handle(self):
        e=self.engine();a=e.agents['a0']
        self.admit(e,a,('sample',[]),('move',[10,20]))
        for operation,args in [('transmit',['$sample','$sample']),('request',['g0','$sample'])]:
            with self.subTest(operation=operation),self.assertRaises(InvalidPlan):
                e._primitive(a,{'op':operation,'args':args})
        proposal=plan(e.now,('wait',[]),requires=['$sample'])
        f=Future();f.set_result(Completion(canonical(proposal)));a.pending=f
        e.step();self.assertIsNone(a.plan_sample);self.assertIsNone(a.plan)

    def test_child_inherits_explicit_observation_but_no_handle_scope(self):
        e=self.engine();a=e.agents['a0']
        self.admit(e,a,('sample',[]),('spawn',['h0','analyst','$sample']))
        observation=next(iter(a.observations.values()))
        e.step()
        for _ in range(12):e.step()
        child=next(agent for agent in e.agents.values() if agent.parent==a.id)
        self.assertIn(observation.id,child.observations)
        self.assertIsNone(child.plan_sample)
        self.assertEqual(child.observations[observation.id].sensor,'s0')
        with self.assertRaises(InvalidPlan):e._resolve_sample_references(child,['$sample'])


if __name__=='__main__':unittest.main()

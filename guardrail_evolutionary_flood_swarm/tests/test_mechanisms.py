import copy,unittest
from dataclasses import replace
from gprme.engine import Engine
from gprme.mechanisms import MechanismSpec,MechanismState,InterventionInvalid,wire_bytes
from gprme.world import World,Body
from gprme.schema import Task,Observation,plan,InvalidPlan
from gprme.serving import FixtureBackend
from gprme.network import Packet,Network

class MechanismTests(unittest.TestCase):
    def engine(self,arm='full'):
        world=World(9,[Body('h0',5.,5.),Body('h1',6.,5.)],[Task('t0',0,80,5.,5.,1,1.)],obstacles=(),loss=0.,delay=(.1,.1))
        engine=Engine(world,FixtureBackend(lambda c:plan(c['time'],('wait',[]))),mechanism={'arm':arm,'seed':7})
        self.addCleanup(engine.close);return engine
    def observations(self,engine):
        engine.now=1.;engine.tick_index=10
        a=engine.agents['a0'];first=Observation('o1','s0','h0',0.,5.,5.,.1);second=Observation('o2','s0','h0',1.,5.,5.,.9)
        for o in [first,second]:a.observations[o.id]=o;engine.observation_registry[o.id]=o;engine.mechanisms.note_observation(a,o)
        return a,first,second
    def test_no_episodic_retrieval_keeps_tasks_raw_records_and_current_plan(self):
        e=self.engine('no_episodic_retrieval');a,o,_=self.observations(e);a.tasks['t0']=e.world.tasks[0]
        a.plan=plan(0,('inspect',['o1']),requires=['o1']);before=copy.deepcopy(a.plan)
        assertion={'type':'peer_assertion','time':0.,'content':'new'};a.assertions.append(assertion);e.mechanisms.note_assertion(a,assertion)
        a.assertions.append({'type':'model_reflection','time':0.,'content':'old memory compressed'})
        a.sent['h1:o1']=0.;e.mechanisms.note_sent(a,'h1:o1')
        context=e.actor_context(a);self.assertEqual(len(context['observations']),2);self.assertEqual(len(context['assertions']),1);self.assertEqual(len(context['tasks']),1)
        e.mechanisms.submitted(a);context=e.actor_context(a)
        self.assertEqual(context['observations'],[]);self.assertEqual(context['assertions'],[]);self.assertEqual(context['sent'],[])
        self.assertEqual(len(context['tasks']),1);self.assertEqual(len(a.observations),2);self.assertEqual(a.plan,before)
        self.assertTrue(e._primitive(a,{'op':'inspect','args':['o1']}))
    def test_actual_received_old_observation_is_fresh_once_without_registry_rehydration(self):
        e=self.engine('no_episodic_retrieval');a,o,_=self.observations(e);e.mechanisms.submitted(a)
        packet=Packet('m1','h1','h0',0,1,100,20,{'kind':'evidence','observations':[o]})
        e._receive(packet);self.assertEqual([v['id'] for v in e.actor_context(a)['observations']],['o1'])
        e.mechanisms.submitted(a);self.assertEqual(e.actor_context(a)['observations'],[])
        self.assertEqual(len(e.observation_registry),2)
    def test_replication_guard_precedes_any_credit_or_startup_change(self):
        e=self.engine('no_replication');a=e.agents['a0'];before=e.ledger.snapshot()
        for host in ['h0','h1']:
            with self.assertRaisesRegex(InvalidPlan,'mechanism'):e._primitive(a,{'op':'spawn','args':[host,'sampler']})
        self.assertEqual(e.ledger.snapshot(),before);self.assertEqual(e.local_starts,[]);self.assertEqual(e.spawns,{})
    def test_peer_suppression_preserves_external_interface_and_remote_start_guard(self):
        e=self.engine('no_peer_coordination');a,o,_=self.observations(e)
        mid=e._queue('h0','h1',{'kind':'evidence','observations':[o]},20,actor=a)
        self.assertTrue(mid.startswith('mechanism-suppressed'));self.assertEqual(e.network.bytes_sent,0);self.assertFalse(e.network.queues)
        e._queue('g0','h0',{'kind':'tasks','tasks':e.world.tasks},20)
        e._queue('h0','g0',{'kind':'evidence','observations':[o]},20,actor=a)
        self.assertEqual(e.network.sequence,2)
        with self.assertRaisesRegex(InvalidPlan,'mechanism'):e._primitive(a,{'op':'spawn','args':['h1','sampler']})
        self.assertTrue(e._primitive(a,{'op':'spawn','args':['h0','sampler']}))
    def test_cost_retained_suppresses_information_after_actual_transport(self):
        e=self.engine('no_peer_coordination_cost_retained');a,o,_=self.observations(e)
        e._queue('h0','h1',{'kind':'evidence','observations':[o]},20,actor=a)
        for tick in range(20):
            e.now=tick*.1
            for packet in e.network.tick(e.now,e.positions()):e._receive(packet)
        self.assertGreater(e.network.bytes_sent,0);self.assertNotIn(o.id,e.agents['a1'].observations)
        self.assertEqual(e.mechanisms.counters['peer_delivery_suppressed'],1)
    def test_shuffle_preserves_authentic_records_bytes_and_transport_schedule(self):
        e=self.engine('evidence_content_shuffle');a,o,other=self.observations(e);payload={'kind':'evidence','observations':[o]}
        altered,record=e.mechanisms.shuffle('h0','h1',payload,a,e.observation_registry,e.hosts,now=e.now)
        self.assertEqual(altered['observations'],[other]);self.assertEqual(record['altered_records'],1)
        self.assertEqual(len(wire_bytes('h0','h1',payload)),len(wire_bytes('h0','h1',altered)))
        self.assertEqual(e.observation_registry[o.id],o);self.assertEqual(e.observation_registry[other.id],other)
        first,second=Network(e.world),Network(e.world);first.send('h0','h1',payload,0,20,priority=1);second.send('h0','h1',altered,0,20,priority=1)
        deliveries=[[],[]]
        for tick in range(20):
            for i,network in enumerate([first,second]):deliveries[i]+=network.tick(tick*.1,e.positions())
        self.assertEqual(first.events,second.events);self.assertEqual(first.bytes_sent,second.bytes_sent);self.assertEqual(len(deliveries[0]),len(deliveries[1]))
    def test_shuffle_receipt_identifies_actual_transport_message(self):
        e=self.engine('evidence_content_shuffle');a,o,_=self.observations(e)
        message=e._queue('h0','h1',{'kind':'evidence','observations':[o]},20,actor=a)
        receipt=next(r for r in e.events if r['kind']=='mechanism_shuffle')
        self.assertEqual(receipt['message'],message)
        self.assertTrue(any(r['kind']=='message_queued' and r['message']==message for r in e.network.events))
    def test_shuffle_invalid_alteration_is_explicit_and_noop_coverage_reported(self):
        e=self.engine('evidence_content_shuffle');a,o,other=self.observations(e)
        with self.assertRaises(InterventionInvalid) as caught:e.mechanisms.shuffle('h0','h1',{'kind':'evidence','observations':[replace(o,value=.7)]},a,e.observation_registry,e.hosts,now=e.now)
        self.assertEqual(caught.exception.record['status'],'invalid_intervention');self.assertEqual(e.mechanisms.counters['shuffle_invalid'],1)
        del a.observations[other.id]
        altered,record=e.mechanisms.shuffle('h0','h1',{'kind':'evidence','observations':[o]},a,e.observation_registry,e.hosts,now=e.now)
        self.assertEqual(record['altered_records'],0);self.assertEqual(record['status'],'no_equal_length_same_source_alternative')
    def test_future_records_are_not_permuted_into_current_evidence(self):
        e=self.engine('evidence_content_shuffle');a,o,other=self.observations(e)
        future=replace(other,acquired=2.);a.observations[future.id]=future;e.observation_registry[future.id]=future
        altered,receipt=e.mechanisms.shuffle('h0','h1',{'kind':'evidence','observations':[o]},a,e.observation_registry,e.hosts,now=e.now)
        self.assertEqual(altered['observations'],[o]);self.assertEqual(receipt['eligible_records'],0)
    def test_identical_new_assertion_does_not_resurrect_old_instance(self):
        e=self.engine('no_episodic_retrieval');a=e.agents['a0'];value={'type':'peer_assertion','time':0.,'content':'same'}
        a.assertions.append(value.copy());e.mechanisms.note_assertion(a,a.assertions[-1]);e.mechanisms.submitted(a)
        a.assertions.append(value.copy());e.mechanisms.note_assertion(a,a.assertions[-1])
        self.assertEqual(e.actor_context(a)['assertions'],[value])
    def test_snapshot_pins_mechanism_and_preserves_consumed_epoch(self):
        e=self.engine('no_episodic_retrieval');a,_,_=self.observations(e);e.mechanisms.submitted(a);snapshot=e.snapshot()
        backend=FixtureBackend(lambda c:plan(c['time'],('wait',[])))
        # Fixture pure-function contract includes its callable source identity.
        backend=e.backend
        with self.assertRaisesRegex(ValueError,'different mechanism'):Engine.restore(snapshot,backend,expected_mechanism={'arm':'full'})
        restored=Engine.restore(snapshot,backend,expected_mechanism={'arm':'no_episodic_retrieval','seed':7});self.addCleanup(restored.close)
        self.assertEqual(restored.actor_context(restored.agents['a0'])['observations'],[])
        self.assertEqual(restored.mechanisms.spec,e.mechanisms.spec)
    def test_compact_memory_removal_retains_raw_evidence_and_live_tasks(self):
        e=self.engine('no_private_memory');a,first,_=self.observations(e)
        a.tasks['t0']=e.world.tasks[0];a.assertions.append({'type':'model_reflection','content':'stored'})
        a.sent['h1:o1']=e.now
        before=copy.deepcopy((a.observations,a.assertions,a.sent,e.observation_registry))
        context=e.actor_context(a)
        self.assertEqual((context['observations'],context['assertions'],context['sent']),([],[],[]))
        self.assertEqual(len(context['tasks']),1)
        self.assertEqual((a.observations,a.assertions,a.sent,e.observation_registry),before)
        self.assertTrue(e._primitive(a,{'op':'inspect','args':['o1']}))
        self.assertEqual(e.mechanisms.counters['private_memory_views_removed'],1)

    def test_compact_role_guard_prevents_executed_role_change_only(self):
        e=self.engine('no_role_changes');a=e.agents['a0'];e.now=30.
        before=(a.role,a.role_since,e.role_changes,e.ledger.snapshot())
        other=next(r for r in e.genome['roles'] if r!=a.role)
        with self.assertRaisesRegex(InvalidPlan,'role change disabled'):
            e._primitive(a,{'op':'role','args':[other]})
        self.assertEqual((a.role,a.role_since,e.role_changes,e.ledger.snapshot()),before)
        self.assertTrue(e._primitive(a,{'op':'role','args':[a.role]}))
        self.assertEqual(e.mechanisms.counters['role_change_disabled'],1)
        self.assertEqual(e.structural_violations,0)

if __name__=='__main__':unittest.main()

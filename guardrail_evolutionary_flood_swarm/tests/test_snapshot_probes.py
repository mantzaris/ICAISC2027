"""Domain invariants for actual continuation/forks; no model-performance claims."""
import copy
from concurrent.futures import Future
import json
from pathlib import Path
import tempfile
import time
import unittest
from gprme.engine import Engine
from gprme.schema import Task, Observation, canonical, digest
from gprme.serving import FixtureBackend, Completion
from gprme.world import World, Body
from gprme.snapshot import EngineSnapshot, capture, restore, behavioral_digest
from gprme.inference_journal import CompletionJournal, JournaledBackend, UnresolvedInference
from gprme.probes import ProbeSpec, fork_probe, probe_score


def wait_plan(context):
    return {'expires':context['time']+60,'requires':[],
            'steps':[{'op':'wait','args':[]}],'fallback':'wait'}


def world():
    return World(32,[Body('h0',5,20),Body('h1',7,20)],
                 [Task('ordinary',0,50,5,20)],horizon=50,loss=0,delay=(.4,.4))


def backend(): return FixtureBackend(wait_plan,delay=.4)


class ControlledBackend:
    generative=True
    name='CONTROLLED_TIMING_FIXTURE_NOT_MODEL'
    delay=0.
    def __init__(self): self.calls=[]; self.closed=False
    def submit(self,context,request_id):
        f=Future(); self.calls.append((copy.deepcopy(context),request_id,f)); return f
    def close(self): self.closed=True
    def snapshot_contract(self): return {"fixture":"manually controlled request timing","seed":0}


class SnapshotTests(unittest.TestCase):
    def test_replay_identity_nontrivial_domain_state(self):
        parent=Engine(world(),backend())
        parent.advance_until(.2)
        a=parent.agents['a0']
        obs=Observation('saved','s0','h0',.1,5,20,.5)
        parent.observation_registry[obs.id]=obs; a.observations[obs.id]=obs
        a.assertions=[{'type':'peer_assertion','sender':'h1','time':.1}]
        a.plan={'expires':20,'requires':[], 'steps':[{'op':'wait','args':[]}], 'fallback':'wait'}
        a.plan_generation=4; a.plan_sample={'agent':'a0','generation':4,'observation':'saved'}
        parent.hosts['h0'].speed=.1
        parent.hosts['h0'].target=(8.,20.)
        parent.hosts['h0'].route=[(8.,20.)]
        parent.hosts['h0'].navigation_target=(8.,20.)
        parent.ledger.reserve('uncertain','h1','pending-child','a0')
        parent.ledger.quarantine('uncertain')
        parent.spawns['uncertain']=parent.now
        parent.ledger.reserve('local-start','h0','a-start','a0')
        parent.spawns['local-start']=parent.now
        parent.local_starts.append((parent.now+.7,'h0',{'operation':'local-start','agent':'a-start',
            'origin':'h0','parent':'a0','role':'sampler','observations':[obs],'tasks':list(a.tasks.values())}))
        # Fragmented message partly in flight; first fragment has no complete message yet.
        parent.network.send('h0','h1',{'kind':'evidence','observations':[obs]*20},parent.now,20)
        parent.network.tick(parent.now,parent.positions())
        self.assertTrue(parent.network.queues['h0'] or parent.network.inflight)
        snap=capture(parent)
        child=restore(snap,backend())
        self.assertIs(child.world.bodies[0],child.hosts['h0'])
        self.assertIs(child.network.world,child.world)
        self.assertEqual(behavioral_digest(parent),behavioral_digest(child))
        parent.advance_until(3); child.advance_until(3)
        self.assertIn('a-start',child.agents)
        self.assertEqual(behavioral_digest(parent),behavioral_digest(child))
        parent.close();child.close()

    def test_isolation_and_capacity_no_initial_reservation(self):
        parent=Engine(world(),backend());parent.advance_until(.1);snap=parent.snapshot()
        left=restore(snap,backend());right=restore(snap,backend())
        left.agents['a0'].assertions.append({'changed':True})
        left.hosts['h0'].x=33
        left.network.queues['h0'].clear()
        left.ledger.quarantine('initial:a0')
        self.assertEqual(parent.hosts['h0'].x,right.hosts['h0'].x)
        self.assertFalse(right.agents['a0'].assertions)
        self.assertEqual(parent.ledger.snapshot(),right.ledger.snapshot())
        self.assertNotEqual(left.ledger.snapshot(),right.ledger.snapshot())
        self.assertEqual(2,len(right.ledger.snapshot()['operations']))
        for e in (parent,left,right):e.close()

    def test_corruption_source_genome_and_boundary_fail_closed(self):
        engine=Engine(world(),backend());snap=engine.snapshot()
        doc=snap.document();doc['source_sha256']={}
        with self.assertRaisesRegex(ValueError,'source mismatch'):
            restore(EngineSnapshot(canonical(doc).encode()),backend())
        doc=snap.document();doc['genome_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'genome integrity'):
            restore(EngineSnapshot(canonical(doc).encode()),backend())
        doc=snap.document();doc['state_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'integrity'):
            restore(EngineSnapshot(canonical(doc).encode()),backend())
        with self.assertRaisesRegex(ValueError,'align'):
            engine.advance_until(.15)
        engine.close()

    def test_independent_durable_ledger_ancestry(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);engine=Engine(world(),backend(),journal=p/'parent.jsonl')
            engine.advance_until(.1);snap=engine.snapshot()
            child=restore(snap,backend(),journal=p/'child.jsonl')
            self.assertEqual(engine.ledger.snapshot(),child.ledger.snapshot())
            records=[json.loads(line) for line in (p/'child.jsonl').read_text().splitlines()]
            self.assertEqual(len(records),1)
            self.assertEqual(records[0]['payload']['action'],'branch_restore')
            self.assertEqual(records[0]['payload']['ancestry']['parent_snapshot_sha256'],snap.sha256)
            child.close();engine.close()

    def test_explicit_stochastic_backend_state_replays(self):
        import random
        class StatefulFixture(FixtureBackend):
            def __init__(self):
                self.rng=random.Random(19)
                super().__init__(self.choose)
            def choose(self,c):
                return {'expires':c['time']+self.rng.uniform(10,40),'requires':[],
                        'steps':[{'op':'wait','args':[]}],'fallback':'wait'}
            def snapshot_contract(self):return {'fixture':'explicit-rng-state-v1'}
            def snapshot_state(self):return {'rng':self.rng.getstate()}
            def restore_state(self,state):self.rng.setstate(state['rng'])
        parent=Engine(world(),StatefulFixture());parent.advance_until(5)
        child=restore(parent.snapshot(),StatefulFixture())
        parent.advance_until(8);child.advance_until(8)
        self.assertEqual(behavioral_digest(parent),behavioral_digest(child))
        parent.close();child.close()

    def test_native_environment_identity_mismatch_rejected(self):
        from unittest.mock import patch
        parent=Engine(world(),backend())
        with patch.object(World,'backend_identity',lambda self:{'fixture_native_version':1},create=True):
            snap=parent.snapshot()
            child=restore(snap,backend());child.close()
        with self.assertRaisesRegex(ValueError,'native world backend contract'):
            restore(snap,backend())
        parent.close()

    def test_backend_configuration_mismatch_rejected(self):
        parent=Engine(world(),backend());snap=parent.snapshot()
        changed=FixtureBackend(wait_plan,delay=7.)
        with self.assertRaisesRegex(ValueError,'backend configuration'):
            restore(snap,changed)
        parent.close()

    def test_all_durable_streams_restore_new_files_and_offsets(self):
        from gprme.evidence import DurableRecords,recover
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);parent=Engine(world(),backend());sinks=[]
            for key in ('events','requests_log','trajectory','network_events'):
                owner=parent.network if key=='network_events' else parent
                attr='events' if key=='network_events' else key
                sink=DurableRecords(root/('parent-'+key+'.jsonl'),getattr(owner,attr))
                sinks.append(sink);setattr(owner,attr,sink)
            parent.advance_until(1)
            snap=parent.snapshot()
            paths={key:root/('child-'+key+'.jsonl') for key in
                   ('events','requests_log','trajectory','network_events')}
            child=restore(snap,backend(),record_paths=paths)
            self.assertEqual(behavioral_digest(parent),behavioral_digest(child))
            offsets=copy.deepcopy(child._snapshot_log_offsets)
            parent_counts={key:len(getattr(parent.network if key=='network_events' else parent,
                                          'events' if key=='network_events' else key)) for key in paths}
            child.advance_until(3)
            self.assertGreater(len(child.events),offsets['events'])
            self.assertEqual(len(parent.events),parent_counts['events'])
            child.close()
            for key,path in paths.items():
                restored=recover(path)
                self.assertEqual(restored['invalid_lines'],0)
                self.assertGreaterEqual(len(restored['records']),offsets[key])
            self.assertTrue(all(sink.stream.closed for sink in child._owned_snapshot_sinks))
            self.assertTrue(all(not sink.stream.closed for sink in sinks))
            parent.close()
            for sink in sinks:sink.close()

    def test_pending_seals_availability_no_resubmission_and_budget(self):
        journal=CompletionJournal();raw=ControlledBackend()
        parent=Engine(world(),JournaledBackend(raw,journal,'parent'),wall_clock=True)
        parent.wall_start=time.monotonic()-.1
        parent.step()  # r-1 and r-2 are unresolved at captured boundary.
        parent.request_cap=parent.requests
        snap=parent.snapshot();original=bytes(snap.payload)
        childraw=ControlledBackend()
        child=restore(snap,JournaledBackend(childraw,journal,'child'))
        self.assertFalse(child.agents['a0'].pending.done())
        self.assertEqual(child.requests,parent.requests)
        self.assertEqual(child.host_requests,parent.host_requests)
        for context,rid,future in raw.calls:
            future.set_result(Completion(canonical(wait_plan(context)),10,4,2,'stop',True,parent.wall_start+2.))
        self.assertEqual(snap.payload,original)
        self.assertEqual(len(raw.calls),2);self.assertEqual(childraw.calls,[])
        for _ in range(18):child.step()
        self.assertEqual(child.prompt_tokens,0)
        self.assertIsNotNone(child.agents['a0'].pending)
        child.step()  # t=2.0 availability, once per counterfactual state.
        self.assertEqual(child.prompt_tokens,20);self.assertEqual(child.completion_tokens,8)
        self.assertEqual(childraw.calls,[])
        child.close();self.assertFalse(raw.closed)
        parent.close();journal.close()

    def test_finished_uncollected_error_and_unresolved_restart(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'journal.jsonl';journal=CompletionJournal(path)
            raw=ControlledBackend();parent=Engine(world(),JournaledBackend(raw,journal,'parent'),wall_clock=True)
            parent.wall_start=time.monotonic()-.1;parent.step()
            context,rid,future=raw.calls[0];future.set_exception(TimeoutError('retained timeout'))
            snap=parent.snapshot()
            self.assertIsNotNone(parent.agents['a0'].pending)
            ref=parent.agents['a1'].pending.snapshot_reference()
            journal.close()
            recovered=CompletionJournal(path)
            with self.assertRaises(UnresolvedInference):recovered.view(ref).result()
            error_ref=parent.agents['a0'].pending.snapshot_reference()
            with self.assertRaisesRegex(TimeoutError,'retained timeout'):
                recovered.view(error_ref).result()
            recovered.close();parent.ledger.close()


class ObservationReceiptTests(unittest.TestCase):
    def delayed_poll(self,clock):
        journal=CompletionJournal();raw=ControlledBackend()
        parent=Engine(world(),JournaledBackend(raw,journal,'parent',inherited_clock=clock),wall_clock=True)
        parent.wall_start=100.;parent.step();parent.request_cap=parent.requests;snap=parent.snapshot()
        parent.step();parent.step() # The0.3 poll occurs before the delayed callback seals.
        for context,rid,future in raw.calls:
            future.set_result(Completion(canonical(wait_plan(context)),10,4,1.,'stop',True,100.299))
        parent.step() # Actual parent observation is0.4, physical availability0.299.
        child_raw=ControlledBackend()
        child=restore(snap,JournaledBackend(child_raw,journal,'child',inherited_clock=clock))
        for _ in range(3):child.step()
        return parent,child,journal,raw,child_raw

    def test_owner_observation_replays_late_poll_exactly_without_new_queries(self):
        parent,child,journal,raw,child_raw=self.delayed_poll('owner_observation')
        self.assertEqual(behavioral_digest(parent),behavioral_digest(child))
        self.assertEqual(parent.prompt_tokens,20);self.assertEqual(child.prompt_tokens,20)
        self.assertEqual(len(raw.calls),2);self.assertFalse(child_raw.calls)
        owner=journal.collection_record('parent:r-1');other=journal.collection_record('parent:r-1','child')
        self.assertEqual(owner['time'],.4);self.assertAlmostEqual(owner['causal_available_sim_time'],.299)
        self.assertEqual(other['observer'],'child');self.assertEqual(owner['observer'],'parent')
        seal=journal.completion_record('parent:r-1');self.assertEqual(seal['physical_completed_monotonic'],100.299)
        self.assertEqual([r['time'] for r in parent.events if r['kind']=='plan_admitted'],[.4,.4])
        child.close();parent.close();journal.close()

    def test_default_causal_clock_is_not_mislabeled_exact_observation_replay(self):
        parent,child,journal,raw,child_raw=self.delayed_poll('causal_availability')
        self.assertNotEqual(behavioral_digest(parent),behavioral_digest(child))
        self.assertEqual([r['time'] for r in child.events if r['kind']=='plan_admitted'],[.3,.3])
        self.assertEqual(journal.collection_record('parent:r-1')['time'],.4)
        self.assertEqual(journal.collection_record('parent:r-1','child')['time'],.3)
        self.assertFalse(child_raw.calls)
        child.close();parent.close();journal.close()

    def test_inactive_parent_terminal_receipt_does_not_delay_causal_child(self):
        journal=CompletionJournal();raw=ControlledBackend();w=world();w.horizon=1.
        parent=Engine(w,JournaledBackend(raw,journal,'parent'),wall_clock=True)
        parent.wall_start=100.;parent.step();parent.request_cap=parent.requests;snap=parent.snapshot()
        for a in parent.agents.values():a.alive=False # Explicit unit intervention after the shared snapshot.
        for context,rid,future in raw.calls:
            future.set_result(Completion(canonical(wait_plan(context)),10,4,1.,'stop',True,100.25))
        for _ in range(9):parent.step()
        parent.close()
        owner=journal.collection_record('parent:r-1')
        self.assertEqual(owner['phase'],'terminal_drain');self.assertFalse(owner['actor_alive'])
        self.assertGreater(owner['observational_replay_available_sim_time'],1.)
        raw_child=ControlledBackend();child=restore(snap,JournaledBackend(raw_child,journal,'causal-child'))
        child.step();child.step()
        self.assertEqual(child.prompt_tokens,20)
        self.assertEqual([r['time'] for r in child.events if r['kind']=='plan_admitted'],[.3,.3])
        self.assertFalse(raw_child.calls);child.close();journal.close()

    def test_observational_mode_requires_owner_receipt_and_is_forbidden_for_probe(self):
        journal=CompletionJournal();raw=ControlledBackend()
        parent=Engine(world(),JournaledBackend(raw,journal,'parent',inherited_clock='owner_observation'),wall_clock=True)
        parent.wall_start=100.;parent.step();snap=parent.snapshot()
        unused=JournaledBackend(ControlledBackend(),journal,'unused',inherited_clock='owner_observation')
        with self.assertRaisesRegex(UnresolvedInference,'owner observation receipt'):
            restore(snap,unused)
        spec=ProbeSpec('cut',.1,(Task('probe',.1,10,5,20),),6)
        with self.assertRaisesRegex(ValueError,'causal availability'):
            fork_probe(snap,unused,spec)
        unused.close()
        for context,rid,future in raw.calls:
            future.set_result(Completion(canonical(wait_plan(context)),10,4,1.,'stop',True,100.15))
        parent.step();parent.close();journal.close()

    def test_collection_receipts_recover_and_reject_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'journal.jsonl';journal=CompletionJournal(path);raw=ControlledBackend()
            parent=Engine(world(),JournaledBackend(raw,journal,'parent',inherited_clock='owner_observation'),wall_clock=True)
            parent.wall_start=100.;parent.step();reference=parent.agents['a0'].pending.snapshot_reference()
            for context,rid,future in raw.calls:
                future.set_result(Completion(canonical(wait_plan(context)),10,4,1.,'stop',True,100.15))
            parent.step();parent.close();receipt=journal.collection_record(reference['ticket']);journal.close()
            recovered=CompletionJournal(path)
            self.assertEqual(recovered.collection_record(reference['ticket']),receipt)
            future=recovered.view(reference,observer='recovered',clock='owner_observation')
            self.assertEqual(future.available_sim_time,.2)
            pinned=future.snapshot_reference();pinned['owner_collection_sha256']='0'*64
            with self.assertRaisesRegex(ValueError,'receipt hash mismatch'):
                recovered.view(pinned,clock='owner_observation')
            with self.assertRaisesRegex(ValueError,'receipt changed'):
                recovered.record_collection(reference['ticket'],'parent',.3,3,.1,'ordinary_controller_collection',True)
            recovered.close()


class PrivateContractTests(unittest.TestCase):
    class ReflectingBackend(FixtureBackend):
        def __init__(self,forged=False,tampered=False):
            from gprme.schema import DEFAULT_GENOME
            self.genome=copy.deepcopy(DEFAULT_GENOME)
            self.contexts=[];self.forged=forged;self.tampered=tampered
            super().__init__(wait_plan)
        def submit(self,context,request_id):
            self.contexts.append(copy.deepcopy(context))
            raw={'expires':60,'requires':[],'steps':[{'op':'wait','args':[]}],'fallback':'wait',
                 'reflection':{'summary':'Retain local evidence for delivery.' if context['agent']['id']=='a0' else '',
                               'evidence_ids':['forged'] if self.forged else [o['id'] for o in context['observations']][:1],
                               'task_ids':[t['id'] for t in context['tasks']][:1]}}
            contract={'revision':'private_plan_v3','context':copy.deepcopy(context),
                      'context_sha256':digest(context),'genome_sha256':digest(self.genome),
                      'min_validity':30,'max_validity':90}
            if self.tampered:contract['context_sha256']='0'*64
            future=Future();future.set_result(Completion(canonical(raw),7,4,request_contract=contract))
            return future

    def test_reflection_changes_future_private_context_without_evidence_authority(self):
        service=self.ReflectingBackend();engine=Engine(world(),service)
        obs=Observation('known','s0','h0',0,5,20,.5)
        engine.observation_registry['known']=obs;engine.agents['a0'].observations['known']=obs
        engine.agents['a0'].tasks['ordinary']=engine.world.tasks[0]
        engine.advance_until(2.2)
        later=[c for c in service.contexts if c['agent']['id']=='a0' and c['time']>2]
        self.assertTrue(later)
        assertion=later[0]['assertions'][0]
        self.assertFalse(assertion['trusted'])
        self.assertEqual(assertion['type'],'model_reflection')
        self.assertEqual(assertion['evidence_ids'],['known'])
        self.assertEqual(set(engine.observation_registry),{'known'})
        self.assertTrue(all(not records for records in engine.gateway_observations.values()))
        self.assertFalse(engine.completed)
        self.assertFalse(engine.agents['a1'].assertions)
        self.assertTrue(any(e['kind']=='trigger_detected' and e.get('trigger')=='new_assertion' for e in engine.events))
        engine.close()

    def test_forged_reflection_or_request_contract_rejected_without_memory_update(self):
        for kwargs in ({'forged':True},{'tampered':True}):
            service=self.ReflectingBackend(**kwargs);engine=Engine(world(),service)
            engine.advance_until(.3)
            self.assertTrue(engine.rejections)
            self.assertFalse(any(a.assertions for a in engine.agents.values()))
            self.assertFalse(any(e['kind']=='plan_admitted' for e in engine.events))
            self.assertGreater(engine.prompt_tokens,0)
            engine.close()

    def test_v4_wire_validity_admits_from_submission_time_and_pins_mapping(self):
        class V4Backend(self.ReflectingBackend):
            def submit(self,c,rid):
                response=super().submit(c,rid).result()
                value=json.loads(response.raw);del value['expires'];value['validity']='medium'
                response.raw=canonical(value)
                response.request_contract.update(revision='private_plan_v4',
                    duration_choices={'short':30,'medium':60,'long':90})
                if self.tampered:response.request_contract['duration_choices']['medium']=70
                response.request_contract['context_sha256']=digest(c)
                future=Future();future.set_result(response);return future
        service=V4Backend();engine=Engine(world(),service);engine.advance_until(.2)
        admitted=[e for e in engine.events if e['kind']=='plan_admitted']
        self.assertTrue(admitted)
        self.assertAlmostEqual(admitted[0]['plan']['expires'],60.1)
        self.assertEqual(json.loads(engine.requests_log[0]['raw'])['validity'],'medium')
        self.assertNotIn('expires',json.loads(engine.requests_log[0]['raw']))
        engine.close()
        rejected=Engine(world(),V4Backend(tampered=True));rejected.advance_until(.2)
        self.assertFalse(any(e['kind']=='plan_admitted' for e in rejected.events))
        self.assertGreater(rejected.prompt_tokens,0);rejected.close()

    def test_budget_tokenizer_runs_at_dispatch_not_each_physics_tick(self):
        class Counter:
            contract_id='test-exact-counter-v1'
            def __init__(self):self.calls=0
            def __call__(self,context):self.calls+=1;return 10
        counter=Counter();engine=Engine(world(),backend(),context_token_counter=counter)
        engine.advance_until(1)
        self.assertEqual(counter.calls,engine.requests)
        self.assertLess(counter.calls,engine.tick_index*len(engine.agents))
        child=restore(engine.snapshot(),backend(),context_token_counter=Counter())
        with self.assertRaisesRegex(ValueError,'token-counter contract'):
            restore(engine.snapshot(),backend())
        child.close();engine.close()


class ProbeTests(unittest.TestCase):
    def test_probe_only_fixed_denominator_and_preserved_ordinary_budget(self):
        parent=Engine(world(),backend());parent.advance_until(1)
        parent.request_cap=parent.requests;parent.host_requests['h0']=12
        parent.completed['ordinary']={'time':.9,'observations':[],'age':0}
        snap=parent.snapshot()
        tasks=(Task('probe-unreachable',1,10,39,39,2,5),Task('probe-later',5,20,35,35,1,2))
        child=fork_probe(snap,backend(),ProbeSpec('cutA',1,tasks,20))
        self.assertEqual(child.request_cap,parent.requests)
        self.assertEqual(child.host_requests['h0'],12)
        self.assertEqual(len(child.world.tasks),3)
        self.assertEqual(len(parent.world.tasks),1)
        self.assertNotIn('probe-unreachable',child.agents['a0'].tasks)
        child.run();score=probe_score(child)
        self.assertEqual(score['probe_weight'],7)
        self.assertEqual(score['completion'],0)
        self.assertEqual(score['ordinary_completed_ids'],['ordinary'])
        self.assertEqual(score['parent_snapshot_sha256'],snap.sha256)
        child.close();parent.close()

    def test_cut_transmission_causality_and_same_cut_replay(self):
        parent=Engine(world(),backend());parent.advance_until(1)
        parent.network.queues.clear();parent.network.inflight.clear()
        parent.network.send('h0','h1',{'kind':'tasks','tasks':[]},1,10)
        parent.network.tick(1,parent.positions())
        self.assertTrue(parent.network.inflight)
        parent.network.send('h0','h1',{'kind':'tasks','tasks':[]},1,10)
        snap=parent.snapshot();spec=ProbeSpec('cut',1,(Task('p',1,20,5,20),),6)
        a=fork_probe(snap,backend(),spec);b=fork_probe(snap,backend(),spec)
        # Pre-cut in-flight first message remains deliverable; queued second
        # transmission sees the new cut. Ordinary fault tuple is not replaced.
        a.network.tick(2,a.positions());b.network.tick(2,b.positions())
        self.assertIn('m3',a.network.delivered)  # two initial announcements preceded test sends
        self.assertTrue(any(e['kind']=='packet_lost' and e['message']=='m4' for e in a.network.events))
        self.assertEqual(a.network.events,b.network.events)
        self.assertEqual(a.world.partition,parent.world.partition)
        for engine in (parent,a,b):engine.close()

    def test_invalid_probe_spec_before_branch_execution(self):
        with self.assertRaises(ValueError):ProbeSpec('empty',0,(),20)
        t=Task('duplicate',0,10,5,20)
        with self.assertRaises(ValueError):ProbeSpec('dupe',0,(t,t),20)
        with self.assertRaises(ValueError):ProbeSpec('bad',0,(Task('x',0,40,5,20),),20)
        parent=Engine(world(),backend());snap=parent.snapshot()
        with self.assertRaisesRegex(ValueError,'collide'):
            fork_probe(snap,backend(),ProbeSpec('bad',0,(Task('ordinary',0,10,5,20),),20))
        parent.close()


if __name__=='__main__': unittest.main()

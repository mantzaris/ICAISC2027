from copy import deepcopy
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch
import unittest
from gprme.evidence_resilience import *
from gprme.serving import FixtureBackend, Completion
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('resilience_audit',ROOT/'analysis/audit_evidence_resilience_v1.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

class EvidenceResilienceTests(unittest.TestCase):
    def run_case(self,arm='evidence_sets',regime='host_failure',cap=2,sharing=True):
        row=scenario(9130001,regime=regime,record_cap=cap,sharing=sharing,loss=0.)
        engine=EvidenceResilienceEngine(world_from_scenario(row),FixtureBackend(forwarding_plan),scenario_record=row,memory_arm=arm,genome=policy_genome(cap))
        engine.run();self.addCleanup(engine.close)
        return engine,audit.audit_physical(engine.events,engine.network.events,engine.world,engine.genome)
    def test_actual_acquisition_delivery_and_fault_exercise(self):
        for regime in REGIMES:
            with self.subTest(regime=regime):
                e,a=self.run_case(regime=regime)
                self.assertEqual(a['counts']['joint_advantage_opportunities'],1)
                self.assertEqual(a['counts']['record_pressure'],1)
                self.assertEqual(a['service']['trusted_acquisitions'],6)
                self.assertEqual(a['selections'][0]['agent'],'a6' if regime=='healthy' else 'a7')
                self.assertTrue(a['completed']);self.assertEqual(e.requests,1)
                self.assertTrue(all(v['time']>12 for v in a['completed'].values()))
    def test_strong_fractional_and_greedy_are_separate_controls(self):
        g,ga=self.run_case('greedy_coverage');f,fa=self.run_case('exact_fractional');j,ja=self.run_case()
        self.assertEqual(g.metrics()['completion'],.3)
        self.assertEqual(f.metrics()['completion'],.3)
        self.assertEqual(j.metrics()['completion'],.4)
        self.assertNotEqual(fa['selections'][0]['selected_ids'],ja['selections'][0]['selected_ids'])
    def test_nonbinding_capacity_eliminates_objective_difference(self):
        e,a=self.run_case(cap=6);f,b=self.run_case('exact_fractional',cap=6)
        self.assertEqual(a['counts']['joint_advantage_opportunities'],0)
        self.assertEqual(a['selections'][0]['selected_ids'],b['selections'][0]['selected_ids'])
        self.assertEqual(e.metrics()['completion'],f.metrics()['completion'])
    def test_without_sharing_no_private_pair_is_created(self):
        e,a=self.run_case(sharing=False)
        self.assertEqual(a['counts']['two_source_complete_candidates'],0)
        self.assertEqual(a['selections'][0]['candidate_records'],0)
        self.assertEqual(e.metrics()['completion'],0)
    def test_factorial_removal_is_exact_and_raw_memory_is_preserved(self):
        for arm in ('current','observations_only','no_observations','no_retrieval'):
            e,a=self.run_case(arm)
            r=next(x['receipt'] for x in e.events if x['kind']=='resilience_selection')
            value,_=select_view(r['base_view'],r['available_observations'],arm,2)
            self.assertEqual(bool(value['observations']),arm in ('current','observations_only'))
            self.assertEqual(bool(value['assertions']),arm in ('current','no_observations'))
            self.assertEqual(bool(value['sent']),arm in ('current','no_observations'))
            self.assertEqual(len(e.agents['a7'].observations),6)
    def test_independent_audit_rejects_forged_private_record(self):
        e,a=self.run_case();events=deepcopy(e.events)
        r=next(x['receipt'] for x in events if x['kind']=='resilience_selection')
        r['available_observations'][0]['value']+=.1
        with self.assertRaises(AssertionError):audit.audit_physical(events,e.network.events,e.world,e.genome)
    def test_independent_audit_rejects_changed_private_task(self):
        e,a=self.run_case();events=deepcopy(e.events)
        r=next(x['receipt'] for x in events if x['kind']=='resilience_selection')
        r['tasks'][0]['weight']+=1
        with self.assertRaisesRegex(AssertionError,'task lacked causal'):audit.audit_physical(events,e.network.events,e.world,e.genome)
    def test_independent_audit_rejects_wrong_greedy_choice(self):
        e,a=self.run_case('greedy_coverage');events=deepcopy(e.events)
        r=next(x['receipt'] for x in events if x['kind']=='resilience_selection')
        r['selected_ids']=[]
        with self.assertRaisesRegex(AssertionError,'greedy independent'):audit.audit_physical(events,e.network.events,e.world,e.genome)
    def test_budget_rejects_extra_physical_records(self):
        e,a=self.run_case();actor=e.agents['a7'];actor.plan=plan(e.now,('wait',[]),ttl=20)
        with self.assertRaisesRegex(InvalidPlan,'uplink record budget'):
            e._primitive(actor,{'op':'transmit','args':['g0',*sorted(actor.observations)]})
    def test_measured_clock_and_accelerated_tail_have_identical_physics(self):
        class Clock:
            def __init__(self):self.now=1000.
            def monotonic(self):return self.now
            def perf_counter(self):return self.now
            def sleep(self,delay):self.now+=delay
        class Backend(FixtureBackend):
            def __init__(self,clock):super().__init__(forwarding_plan);self.clock=clock
            def submit(self,context,request_id):
                end=self.clock.now+.35;clock=self.clock
                response=Completion(canonical(forwarding_plan(context)),completed_monotonic=end)
                class Future:
                    def done(self):return clock.now>=end
                    def result(self):return response
                return Future()
        outputs=[];elapsed=[]
        for accelerate in (True,False):
            clock=Clock();row=scenario(9130001,loss=0.)
            with patch('gprme.evidence_resilience.time',clock):
                e=EvidenceResilienceEngine(world_from_scenario(row),Backend(clock),wall_clock=True,
                    scenario_record=row,memory_arm='evidence_sets',genome=policy_genome(),accelerate_settled=accelerate)
                e.advance_until(40.);outputs.append((e.completed,e.trajectory,e.network.events));elapsed.append(clock.now-1000.);e.close()
        self.assertTrue(outputs[0][0], 'timing equivalence must exercise actual completed service')
        self.assertTrue(all(v['time']>=12.35 for v in outputs[0][0].values()))
        self.assertEqual(outputs[0],outputs[1]);self.assertLess(elapsed[0],elapsed[1])

if __name__=='__main__':unittest.main()

from copy import deepcopy
import unittest
from gprme.mobility_evidence import ExecutionEvidenceEngine, MOTION_LIMITS
from gprme.execution_evidence import study_genome, study_scenario, ExecutionEvidenceEngine as OriginalEngine
from gprme.evidence_resilience import forwarding_plan, world_from_scenario
from gprme.mobility_serving import SYSTEM, messages
from gprme.execution_serving import SYSTEM as ORIGINAL_SYSTEM
from gprme.serving import FixtureBackend
from gprme.schema import plan
from gprme.world import World, Body

class MobilityEvidenceTests(unittest.TestCase):
    settings={'prefix_loss':0.,'generous':{'deadline':40.,'bytes_per_second':2048.,'loss':0.}}
    def engine(self,kind=ExecutionEvidenceEngine,selector='evidence_sets',callback=forwarding_plan):
        row=study_scenario(9150000,'host_failure',4,'generous',self.settings)
        e=kind(world_from_scenario(row),FixtureBackend(callback),scenario_record=row,selector=selector,genome=study_genome(4))
        e.run();e.close();return e
    def test_zero_initial_speed_is_not_immobility(self):
        e=self.engine(callback=lambda c:plan(c['time'],('move',['10','20']),ttl=30))
        r=next(x['receipt'] for x in e.events if x['kind']=='resilience_selection')
        m=r['base_view']['host']['mobility']
        self.assertEqual(m['current_speed_m_s'],0.)
        self.assertEqual(m['speed_limit_m_s'],.5)
        self.assertLess(e.hosts['h7'].x,11.)
        self.assertTrue(any(x['kind']=='primitive_executed' and x.get('op')=='move' for x in e.events))
    def test_context_changes_facts_without_changing_private_evidence_or_physics(self):
        old=self.engine(OriginalEngine);new=self.engine()
        a=next(x['receipt'] for x in old.events if x['kind']=='resilience_selection')
        b=next(x['receipt'] for x in new.events if x['kind']=='resilience_selection')
        view=deepcopy(b['base_view']);view['host'].pop('mobility')
        self.assertEqual(a['base_view'],view)
        self.assertEqual(a['final_ids'],b['final_ids'])
        self.assertEqual(old.completed,new.completed)
        self.assertEqual(old.trajectory,new.trajectory)
        self.assertEqual(old.network.events,new.network.events)
    def test_actual_controller_bounds_match_advertised_limits(self):
        b=Body('h0',5.,5.);b.target=(15.,5.);world=World(9150000,[b],[],obstacles=())
        velocities=[]
        for _ in range(80):world.physics();velocities.append(b.speed)
        self.assertGreater(b.x,7.)
        self.assertAlmostEqual(max(velocities),MOTION_LIMITS['speed_limit_m_s'])
        self.assertLessEqual(max(abs(a-b)/world.dt for a,b in zip([0.]+velocities,velocities)),MOTION_LIMITS['acceleration_limit_m_s2']+1e-12)
    def test_both_encodings_and_selectors_receive_same_truthful_prompt(self):
        self.assertIn('Allow queue delay and travel at 0.5 m/s.',ORIGINAL_SYSTEM)
        self.assertNotIn('Allow queue delay and travel at 0.5 m/s.',SYSTEM)
        self.assertIn('Current speed zero does not mean immobile.',SYSTEM)
        self.assertIn('minimum_center_separation_m',SYSTEM)
        self.assertIn('move_arrival_radius_m',SYSTEM)
        systems=[]
        for selector in ('evidence_sets','minimal_certificate'):
            e=self.engine(selector=selector)
            c=next(x['receipt']['base_view'] for x in e.events if x['kind']=='resilience_selection')
            for encoding in ('literal','compact'):systems.append(messages(study_genome(4),c,encoding)[0])
        self.assertTrue(all(x==systems[0] for x in systems))
if __name__=='__main__':unittest.main()

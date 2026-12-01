import unittest
from gprme.baselines import ClassicalConfig, TunableClassical
from gprme.engine import Engine
from gprme.world import development_world
from gprme.serving import FixtureBackend
from gprme.schema import Task, Observation, compile_plan

class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.controller=TunableClassical()
        self.e=Engine(development_world(2100),FixtureBackend(self.controller.decide))
        self.a=self.e.agents['a0']
    def tearDown(self): self.e.close()
    def test_no_evaluator_task_leak(self):
        c=self.e.actor_context(self.a)
        self.assertEqual(c['tasks'],[])
        self.assertEqual(self.controller.decide(c)['steps'][0]['op'],'wait')
    def test_received_target_causes_real_move(self):
        self.a.tasks['visible']=Task('visible',0,80,8,18,1,3)
        p=compile_plan(self.controller.decide(self.e.actor_context(self.a)))
        self.assertEqual(p['steps'][0],{'op':'move','args':['8','18']})
        self.a.plan=p
        self.assertFalse(self.e._primitive(self.a,p['steps'][0]))
        self.e.world.physics()
        self.assertEqual(self.e.hosts['h0'].target,(8.,18.))
    def test_sends_received_real_observation(self):
        self.a.tasks['visible']=Task('visible',0,80,4,17,1,3)
        o=Observation('real','s0','h0',0,4,17,.4)
        self.a.observations[o.id]=o
        p=self.controller.decide(self.e.actor_context(self.a))
        self.assertEqual(p['steps'][0],{'op':'transmit','args':['g0','real']})
    def test_reject_invalid_tuning(self):
        for kw in ({'allocation':'oracle'},{'plan_ttl':0},{'sample_refresh':float('nan')}):
            with self.assertRaises(ValueError): ClassicalConfig(**kw)
if __name__=='__main__': unittest.main()

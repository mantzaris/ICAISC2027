import copy
import unittest
import numpy as np
import torch
from gprme.mappo import ActorCritic,MAPPOController,action_set,encode_context,finish_trajectory,ppo_update
from gprme.schema import compile_plan,Task,Observation,DEFAULT_GENOME
from gprme.serving import FixtureBackend
from gprme.engine import Engine
from gprme.world import development_world

torch.set_num_threads(1)
class MAPPOTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(30)
        self.model=ActorCritic(16)
        self.e=Engine(development_world(2700),FixtureBackend(lambda c:None))
        self.a=self.e.agents['a0'];self.roles=DEFAULT_GENOME['roles']
    def tearDown(self):self.e.close()
    def context(self):return self.e.actor_context(self.a)
    def test_no_hidden_tasks_or_future_faults(self):
        before=self.context();features=encode_context(before);actions=action_set(before,self.roles)
        self.e.world.tasks=[Task('secret',10,90,39,39)]
        self.e.world.host_failure=(2,'h0')
        after=self.context()
        np.testing.assert_array_equal(features,encode_context(after))
        self.assertEqual(actions.plans,action_set(after,self.roles).plans)
    def test_all_candidate_plans_compile(self):
        self.a.tasks['received']=Task('received',0,90,8,18)
        self.a.observations['observed']=Observation('observed','s0','h0',0,4,17,.4)
        actions=action_set(self.context(),self.roles)
        self.assertEqual(len(actions.plans),len(actions.features))
        ops=set()
        for p in actions.plans:
            compile_plan(p)
            for s in p['steps']:ops.add(s['op'])
        self.assertEqual(ops,set(('move','sample','inspect','request','transmit','role','spawn','retire','wait')))
    def test_central_critic_never_enters_actor(self):
        c=self.context();one=MAPPOController(self.model,self.roles,seed=21)
        two=MAPPOController(self.model,self.roles,seed=21)
        one.training_state=lambda:(np.zeros(640,dtype=np.float32),0.)
        two.training_state=lambda:(np.ones(640,dtype=np.float32),.9)
        self.assertEqual(one.decide(c),two.decide(c))
        self.assertEqual(one.records[0]['old_logp'],two.records[0]['old_logp'])
        self.assertNotEqual(one.records[0]['old_value'],two.records[0]['old_value'])
    def test_elapsed_reward_timing_and_post_retirement_credit(self):
        rows=[{'agent':'a','time':1,'reward_before':0.,'old_value':.2},
              {'agent':'a','time':3,'reward_before':.3,'old_value':.1}]
        finish_trajectory(rows,1.,5,gamma=.5,lam=1.,reward_events=[(2,.3),(5,.7)])
        self.assertAlmostEqual(rows[1]['advantage'],.25*.7-.1)
        self.assertAlmostEqual(rows[0]['advantage'],.5*.3+.25*.1-.2+.25*(.25*.7-.1))
        early=[{'agent':'a','time':0,'reward_before':0.,'old_value':0.}]
        late=copy.deepcopy(early)
        finish_trajectory(early,1.,60,reward_events=[(1,1.)])
        finish_trajectory(late,1.,60,reward_events=[(50,1.)])
        self.assertGreater(early[0]['return'],late[0]['return'])
        # No subsequent decision after retirement: later team benefit remains.
        self.assertGreater(late[0]['return'],0.)
        with self.assertRaises(ValueError):finish_trajectory(copy.deepcopy(late),.5,60,reward_events=[(50,1.)])
    def test_real_optimizer_changes_parameters_without_nonfinite_loss(self):
        policy=MAPPOController(self.model,self.roles,seed=15)
        policy.training_state=lambda:(np.zeros(640,dtype=np.float32),0.)
        for i in range(4):
            self.e.now=i*2.;policy.decide(self.context())
        rows=finish_trajectory(policy.records,.5,10,reward_events=[(9,.5)])
        before=[p.detach().clone() for p in self.model.parameters()]
        result=ppo_update(self.model,torch.optim.Adam(self.model.parameters(),lr=.001),rows,epochs=2)
        self.assertTrue(any(not torch.equal(a,b) for a,b in zip(before,self.model.parameters())))
        self.assertTrue(all(np.isfinite(v) for r in result for v in r.values()))
if __name__=='__main__':unittest.main()

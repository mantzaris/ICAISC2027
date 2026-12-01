import copy
import ast,hashlib,json,random,tempfile
from pathlib import Path
from unittest.mock import patch
import unittest
import numpy as np
import torch
from gprme.mappo import ActorCritic,MAPPOController,action_set,encode_context,finish_trajectory,ppo_update,CentralCriticState,save_training_checkpoint,load_training_checkpoint,TrainingBackend,mark_training_eligibility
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
    def test_actor_feature_functions_remain_byte_identical(self):
        import gprme.mappo as module
        source=Path(module.__file__).read_text();nodes=ast.parse(source).body
        reference=json.loads((Path(__file__).resolve().parents[1]/'data/manifests/mappo_actor_representation_v3.json').read_text())['function_sha256']
        actual={n.name:hashlib.sha256(ast.get_source_segment(source,n).encode()).hexdigest() for n in nodes if isinstance(n,ast.FunctionDef) and n.name in reference}
        self.assertEqual(actual,reference)
    def test_critic_pool_phase_is_causal_and_never_budgets_actor_views(self):
        central=CentralCriticState(self.e)
        with patch.object(self.e,'actor_context',wraps=self.e.actor_context) as projection:
            first,reward=central();self.a.assertions.append({'content':'later within tick'})
            second,_=central()
            self.assertIs(first,second)
            self.assertTrue(all(call.kwargs=={'apply_budget':False} for call in projection.call_args_list))
            self.assertEqual(projection.call_count,len(self.e.agents))
            self.e.completed[self.e.world.tasks[0].id]={'time':self.e.now}
            _,later_reward=central();self.assertGreater(later_reward,reward)
            self.e.tick_index+=1;self.e.now+=self.e.world.dt
            third,_=central();self.assertFalse(np.array_equal(first,third))
        self.assertEqual(central.meters()['pool_builds'],2)
    def test_checkpoint_restores_optimizer_rollout_and_all_cpu_rngs(self):
        optimizer=torch.optim.Adam(self.model.parameters(),lr=.001)
        policy=MAPPOController(self.model,self.roles,seed=15);policy.training_state=lambda:(np.zeros(640,dtype=np.float32),0.)
        policy.decide(self.context());batch=finish_trajectory(policy.records,.5,10,reward_events=[(9,.5)])
        ppo_update(self.model,optimizer,batch,epochs=1)
        contract={'steps_per_episode':1800,'target_joint_transitions':3600,'episodes_per_update':2,'seed':3100,'source_digest':'frozen','config_sha256':'config','genome_sha256':'genome','counter_contract_id':'counter'}
        progress={'episodes':1,'joint_transitions':1800,'updates':0,'next_actor_seed':310000001}
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'work') as directory:
            path=Path(directory)/'checkpoint.pt.gz'
            save_training_checkpoint(path,self.model,optimizer,contract=contract,progress=progress,batch=batch,last_policy_rng=policy.generator.get_state())
            expected=(random.random(),np.random.rand(),torch.rand(4));expected_state=copy.deepcopy(self.model.state_dict());expected_opt=copy.deepcopy(optimizer.state_dict())
            random.seed(2);np.random.seed(2);torch.manual_seed(2)
            for parameter in self.model.parameters():parameter.data.zero_()
            loaded=load_training_checkpoint(path,self.model,optimizer,expected_contract=contract)
            self.assertEqual(random.random(),expected[0]);self.assertEqual(np.random.rand(),expected[1]);self.assertTrue(torch.equal(torch.rand(4),expected[2]))
            for key,value in self.model.state_dict().items():self.assertTrue(torch.equal(value,expected_state[key]))
            for key,value in optimizer.state_dict()['state'].items():
                for name,tensor in value.items():self.assertTrue(torch.equal(tensor,expected_opt['state'][key][name]))
            np.testing.assert_array_equal(loaded['batch'][0]['context'],batch[0]['context'])
            self.assertTrue(torch.equal(loaded['last_policy_rng'],policy.generator.get_state()))
            with patch('gprme.mappo.torch.load',side_effect=AssertionError('unverified pickle loaded')):
                with self.assertRaises(ValueError):load_training_checkpoint(path,self.model,optimizer,expected_contract={**contract,'source_digest':'different'})
                with path.open('ab') as stream:stream.write(b'corrupt')
                with self.assertRaises(ValueError):load_training_checkpoint(path,self.model,optimizer,expected_contract=contract)
    def test_training_request_identity_never_enters_actor_context(self):
        policy=MAPPOController(self.model,self.roles,seed=13)
        policy.training_state=lambda:(np.zeros(640,dtype=np.float32),0.)
        backend=TrainingBackend(policy);context=self.context();original=copy.deepcopy(context)
        backend.submit(context,'request-one').result()
        self.assertEqual(context,original);self.assertNotIn('request_id',context)
        self.assertEqual(policy.records[0]['request_id'],'request-one')
        with self.assertRaises(AssertionError):backend.submit(context,'request-one')
    def test_terminal_only_rows_masked_before_gae_and_normalization(self):
        rows=[{'request_id':'invalid','agent':'a','time':1.,'reward_before':0.,'old_value':.2},
              {'request_id':'last-admitted','agent':'b','time':179.9,'reward_before':0.,'old_value':.2},
              {'request_id':'terminal','agent':'a','time':180.,'reward_before':0.,'old_value':.3}]
        logs=[{'request_id':'invalid','ready_time':2.,'raw':'invalid action rejected by enforcer'},
              {'request_id':'last-admitted','ready_time':180.,'raw':'normal last-tick admission'},
              {'request_id':'terminal','ready_time':None,'terminal_or_inactive_agent':True,'executed':False}]
        mark_training_eligibility(rows,logs)
        trainable=finish_trajectory(rows,0.,180.,reward_events=[])
        self.assertEqual([r['request_id'] for r in trainable],['invalid','last-admitted'])
        self.assertEqual(len(rows),3);self.assertFalse(rows[-1]['actor_training_eligible'])
        self.assertNotIn('advantage',rows[-1]);self.assertIn('not_admitted',rows[-1]['actor_mask_reason'])
        with self.assertRaises(ValueError):mark_training_eligibility([{'request_id':'missing'}],logs)
    def test_checkpoint_rejects_mid_episode_and_stale_rollout(self):
        contract={'steps_per_episode':1800,'target_joint_transitions':3600,'episodes_per_update':2,'seed':3100}
        optimizer=torch.optim.Adam(self.model.parameters(),lr=.001)
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'work') as directory:
            path=Path(directory)/'checkpoint.pt.gz'
            with self.assertRaises(ValueError):save_training_checkpoint(path,self.model,optimizer,contract=contract,progress={'episodes':1,'joint_transitions':1799,'updates':0,'next_actor_seed':310000001},batch=[])
            with self.assertRaises(ValueError):save_training_checkpoint(path,self.model,optimizer,contract=contract,progress={'episodes':2,'joint_transitions':3600,'updates':1,'next_actor_seed':310000002},batch=[{}])
            self.assertFalse(path.exists())

if __name__=='__main__':unittest.main()

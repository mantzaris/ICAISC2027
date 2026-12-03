"""Non-generative checks of identity, locality and complete-evidence selection."""
from copy import deepcopy
from dataclasses import asdict
import itertools,random,unittest
from gprme.schema import Task,Observation,DEFAULT_GENOME,plan
from gprme.evidence_memory import eligible,support,objective,candidate_pool,select_records,transform,EvidenceMemoryEngine
from gprme.engine import Engine
from gprme.serving import FixtureBackend
from gprme.world import World,Body

def task(i='t',sources=2,weight=3,x=5,y=5):return asdict(Task(i,0,100,x,y,sources,weight,max_age=15))
def obs(i='o',sensor='s0',at=95,x=5,y=5):return asdict(Observation(i,sensor,'h'+sensor[1:],at,x,y,.5))
def view(records,tasks):return {'time':100,'agent':{'id':'a0'},'observations':deepcopy(records),'tasks':tasks,'assertions':[{'text':'untrusted'}],'sent':['s']}

class EvidenceMemoryTests(unittest.TestCase):
 def test_eligibility_boundaries(self):
  t=task();o=obs(at=85);self.assertTrue(eligible(o,t,100))
  for modified in [dict(o,acquired=84.99),dict(o,acquired=101),dict(o,modality='other'),dict(o,x=7.01)]:self.assertFalse(eligible(modified,t,100))
  self.assertFalse(eligible(obs(at=80),dict(t,release=81,max_age=30),100))
 def test_copies_cannot_create_second_sensor(self):
  a=[obs('a'),obs('b')];self.assertFalse(support(a,[task()],100)[0]['complete'])
  a.append(obs('c','s1'));self.assertTrue(support(a,[task()],100)[0]['complete'])
 def test_no_retrieval_preserves_input_and_tasks(self):
  old=view([obs()],[task()]);before=deepcopy(old);out,_=transform(old,old['observations'],'no_retrieval')
  self.assertEqual(old,before);self.assertEqual(out['tasks'],old['tasks']);self.assertEqual([out[k] for k in ('observations','assertions','sent')],[[],[],[]])
 def test_current_preserves_every_field(self):
  old=view([obs()],[task()]);out,_=transform(old,old['observations'],'current');self.assertEqual(old,out)
 def test_selectors_leave_assertions_sent_and_task_order(self):
  old=view([obs()],[task()])
  for arm in ['greedy_coverage','evidence_sets']:
   out,_=transform(old,old['observations'],arm)
   for key in ('tasks','assertions','sent'):self.assertEqual(out[key],old[key])
 def test_no_invented_or_mutated_records(self):
  records=[obs('a','s0'),obs('b','s1')];v=view(records,[task()]);before=deepcopy(records)
  for arm in ['greedy_coverage','evidence_sets']:
   out,_=transform(v,records,arm);self.assertTrue(all(x in records for x in out['observations']));self.assertEqual(records,before)
 def test_unknown_duplicate_observation_rejected(self):
  with self.assertRaisesRegex(ValueError,'duplicate'):transform(view([obs()],[task()]),[obs(),obs()],'current')
 def test_equivalent_newest_retained_and_cap_disclosed(self):
  records=[obs('old','s0',90),obs('new','s0',95),obs('other','s1')]
  pool,info=candidate_pool(records,[task()],100,1);self.assertEqual(len(pool),1);self.assertEqual(info['eligible_equivalence_classes'],2);self.assertTrue(info['candidate_pool_truncated']);self.assertNotIn('old',[o['id'] for o in pool])
 def test_joint_completion_differs_from_fractional_greedy(self):
  tasks=[task('high_partial',2,5,10,10),task('complete_pair',2,4)]
  records=[obs('a','s0',x=10,y=10),obs('b','s1'),obs('c','s2')]
  greedy=select_records(records,tasks,100,'greedy_coverage',2);joint=select_records(records,tasks,100,'evidence_sets',2)
  self.assertEqual(objective(greedy,tasks,100)[0],0);self.assertEqual(objective(joint,tasks,100)[0],4)
 def test_exact_matches_independent_exhaustive_oracle(self):
  rng=random.Random(338)
  for _ in range(30):
   tasks=[task('t'+str(i),rng.choice([1,2]),rng.randint(1,5),x=i*4,y=5) for i in range(3)]
   records=[obs('o'+str(j),'s'+str(rng.randrange(3)),x=rng.randrange(3)*4,y=5) for j in range(6)]
   selected=select_records(records,tasks,100,'evidence_sets',3)
   def complete(xs):return sum(t['weight'] for t in tasks if len({o['sensor'] for o in xs if eligible(o,t,100)})>=t['sources'])
   optimum=max(complete(xs) for n in range(4) for xs in itertools.combinations(records,n))
   self.assertEqual(complete(selected),optimum);self.assertLessEqual(len(selected),3)
 def test_empty_and_ineligible_views_do_not_fill_with_noise(self):
  records=[obs(at=0)];v=view(records,[task()])
  for arm in ['greedy_coverage','evidence_sets']:
   out,_=transform(v,records,arm);self.assertEqual(out['observations'],[])
 def test_engine_does_not_mutate_private_store_or_trigger_view(self):
  g=deepcopy(DEFAULT_GENOME);g['memory'][0]['limit']=8
  e=EvidenceMemoryEngine(World(22,[Body('h0',5,5)],[Task('t',0,10,5,5)],horizon=1),FixtureBackend(lambda c:plan(c['time'],('wait',[]))),genome=g,memory_arm='no_retrieval')
  try:
   a=e.agents['a0'];a.observations['o']=Observation('o','s0','h0',0,5,5,.5);a.tasks['t']=e.world.tasks[0]
   before=deepcopy(a.observations);self.assertEqual(len(e.actor_context(a,apply_budget=False)['observations']),1)
   self.assertEqual(e.actor_context(a)['observations'],[]);self.assertEqual(before,a.observations)
  finally:e.close()
 def test_current_engine_context_matches_original(self):
  g=deepcopy(DEFAULT_GENOME);g['memory'][0]['limit']=8
  w=lambda:World(22,[Body('h0',5,5)],[Task('t',0,10,5,5)],horizon=1)
  b=lambda:FixtureBackend(lambda c:plan(c['time'],('wait',[])))
  a=Engine(w(),b(),genome=g);e=EvidenceMemoryEngine(w(),b(),genome=g,memory_arm='current')
  try:self.assertEqual(a.actor_context(a.agents['a0']),e.actor_context(e.agents['a0']))
  finally:a.close();e.close()
if __name__=='__main__':unittest.main()

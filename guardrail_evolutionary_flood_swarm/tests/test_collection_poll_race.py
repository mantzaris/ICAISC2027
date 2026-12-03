"""A future becoming complete between polls must not bypass its causal clock."""
import unittest
from gprme.engine import Engine
from gprme.schema import canonical,plan,Task
from gprme.serving import Completion,FixtureBackend
from gprme.world import World,Body
class RacingFuture:
 def __init__(self,ready_poll):self.polls=0;self.ready_poll=ready_poll;self.collections=[]
 def done(self):self.polls+=1;return self.polls>=self.ready_poll
 def result(self):return Completion(canonical(plan(0,('wait',[]))),10,4,completed_monotonic=100.8)
 def record_collection(self,now,tick,dt,phase,alive):
  if phase=='ordinary_controller_collection' and now+1e-8<.8:raise ValueError('collection before causal availability')
  self.collections.append(now)
class JournalRacingFuture(RacingFuture):
 @property
 def available_sim_time(self):return .8
class CollectionPollRaceTests(unittest.TestCase):
 def test_completion_between_polls_never_bypasses_availability(self):
  for cls in (RacingFuture,JournalRacingFuture):
   for ready_poll in (2,3):
    with self.subTest(future=cls.__name__,ready_poll=ready_poll):
     backend=FixtureBackend(lambda c:plan(c['time'],('wait',[])))
     e=Engine(World(1,[Body('h0',5,5)],[Task('t',0,1,5,5)],horizon=1),backend,wall_clock=True)
     e.wall_start=100.;e.now=.1;e.tick_index=1;a=e.agents['a0'];f=cls(ready_poll);a.pending=f;a.ready=.1;a.request_id='race';a.completion_clock_set=False
     try:
      for _ in range(3):e._collect_pending(a)
      self.assertIs(a.pending,f);self.assertFalse(f.collections);self.assertFalse(any(x['kind']=='plan_admitted' for x in e.events));self.assertAlmostEqual(a.ready,.8)
      e.now=.8;e.tick_index=8;e._collect_pending(a)
      self.assertIsNone(a.pending);self.assertEqual(f.collections,[.8]);self.assertEqual(len([x for x in e.events if x['kind']=='plan_admitted']),1)
     finally:
      a.pending=None;e.close()
if __name__=='__main__':unittest.main()

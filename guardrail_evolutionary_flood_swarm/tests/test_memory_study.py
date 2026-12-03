"""Study freeze, order, denominators and zero-call fixture execution checks."""
from copy import deepcopy
from pathlib import Path
from collections import Counter
from dataclasses import asdict
import tempfile,unittest
from gprme.aggregate import reference,checked
from gprme.schema import DEFAULT_GENOME,digest,plan,Task
from gprme.jobs import JobSpec
from gprme.serving import FixtureBackend
from gprme.world import World,Body
from gprme.memory_study import registry,matrix,validate_freeze,diagnostic_fixtures,MemoryWorker
ROOT=Path(__file__).resolve().parents[1]
def config():
 ref=reference(ROOT/'configs/memory_study_v1.json');scope=checked(ref);genome=deepcopy(DEFAULT_GENOME);genome['memory'][0]['limit']=8
 return {'protocol':ref,'policy':{'method':'FULL','policy_seed':3100,'genome':genome,'genome_sha256':digest(genome)},'world_registry':registry(scope),'source_commit':'fixture','worker_contract':{'execution':{'model_revision':'model','tokenizer_revision':'tokenizer'}}}
class MemoryStudyTests(unittest.TestCase):
 def test_matrix_complete_paired_and_order_balanced(self):
  cfg=config();rows=matrix(cfg)['rows'];self.assertEqual(len(rows),72)
  self.assertEqual(set(Counter(r['condition'] for r in rows).values()),{18})
  self.assertEqual(len({r['job']['block']+str(r['generation_repeat']) for r in rows}),72)
  for block in range(18):
   part=[r for r in rows if r['block_index']==block];self.assertEqual(len({r['job']['generation_seed'] for r in part}),1);self.assertEqual(len({r['condition'] for r in part}),4)
  for arm in {r['condition'] for r in rows}:
   counts=Counter(r['position_in_block'] for r in rows if r['condition']==arm);self.assertLessEqual(max(counts.values())-min(counts.values()),1)
  self.assertEqual(matrix(cfg)['rows'],rows)
 def test_worlds_match_unmodified_generator_and_protocol(self):
  cfg=config();w=cfg['world_registry']['worlds'];self.assertEqual(len(w),6);self.assertEqual(Counter(x['regime'] for x in w.values()),{'healthy':2,'partition':2,'host':2})
  self.assertTrue(all(len(x['world']['bodies'])==8 and x['world']['horizon']==180 for x in w.values()))
 def test_freeze_detects_matrix_or_policy_change(self):
  c=config();m=matrix(c);f={'schema':'gprme.memory_freeze.v1','status':'FROZEN','configuration_sha256':digest(c),'matrix_sha256':digest(m)};f['protocol_hash']=digest(f)
  validate_freeze(c,f,m)
  changed=deepcopy(m);changed['rows'].pop()
  with self.assertRaises(ValueError):validate_freeze(c,f,changed)
  changed=deepcopy(c);changed['policy']['policy_seed']=2
  with self.assertRaises(ValueError):validate_freeze(changed,f,m)
 def test_diagnostics_are_explicitly_synthetic_and_deterministic(self):
  a=diagnostic_fixtures(2);self.assertEqual(a,diagnostic_fixtures(2));self.assertEqual(len(a['cases']),128);self.assertEqual(a['evidence_class'],'synthetic_static_memory_views');self.assertNotEqual(a,diagnostic_fixtures(3))
 def test_worker_uses_requested_arm_and_retains_accounting(self):
  for arm in ('current','no_retrieval','greedy_coverage','evidence_sets'):
   with self.subTest(arm=arm),tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
    root=Path(tmp);cfg=config();policy=cfg['policy']
    def make(policy):
     b=FixtureBackend(lambda c:plan(c['time'],('wait',[])));b.name='FULL';b.genome=policy['genome'];b.context_token_counter=None;return b
    worker=MemoryWorker(cfg,'fixture',ROOT,fixture=True,backend_factory=make)
    w=asdict(World(2,[Body('h0',5,5)],[Task('t',0,.2,5,5)],horizon=.2,obstacles=(),gateways={'g0':(5,5)},loss=0,delay=(.1,.1)))
    row={'phase':'memory_extension','condition':arm,'generation_repeat':0};spec=JobSpec('FULL','FIXTURE','f',0,3100,2,'cpu_reference_v1','reference',policy['genome_sha256'],'f','m','t','f')
    value,cost=worker.execute_memory(row,spec,'a',root/'episode',policy,{'world':w})
    self.assertEqual(cost['requests'],0);self.assertEqual(value['metrics']['memory_arm'],arm);self.assertEqual(value['metrics']['status'],'completed')
if __name__=='__main__':unittest.main()

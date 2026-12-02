import importlib.util,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('compact_clock_v2',ROOT/'analysis/analyze_compact_study_v2.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class CompactClockTests(unittest.TestCase):
 def records(self,generative=False):
  context={'time':.1};stamp=100.1 if generative else None
  return [{'value':{'event':'dispatch','ticket':'owner:r1','owner':'owner','request_id':'r1','generative':generative,'timing':None,'context':context,'context_sha256':a.digest(context),'minimum_ready_sim_time':.1,'wall_origin':100.}},
   {'value':{'event':'completion','ticket':'owner:r1','available_sim_time':.1,'physical_completed_monotonic':stamp,'error':None,'response':{'completed_monotonic':stamp,'generated':generative}}},
   {'value':{'event':'collection','ticket':'owner:r1','observer':'owner','dt':.1,'time':.1,'tick':1,'causal_available_sim_time':.1,'phase':'ordinary_controller_collection','actor_alive':True,'observational_replay_available_sim_time':.1}}]
 def test_reference_clock_does_not_require_physical_timestamp(self):
  with patch.object(a,'chain',return_value=self.records()):self.assertEqual(len(a.journal(Path('.'),generative=False)[0]),1)
 def test_actual_wall_clock_still_required_for_generative(self):
  rows=self.records(True)
  with patch.object(a,'chain',return_value=rows):a.journal(Path('.'),generative=True)
  rows[1]['value']['response']['completed_monotonic']=None
  with patch.object(a,'chain',return_value=rows),self.assertRaisesRegex(AssertionError,'stamp missing'):a.journal(Path('.'),generative=True)
 def test_reference_cannot_claim_generated_response(self):
  rows=self.records();rows[1]['value']['response']['generated']=True
  with patch.object(a,'chain',return_value=rows),self.assertRaisesRegex(AssertionError,'reference response'):a.journal(Path('.'),generative=False)
 def test_reference_availability_must_equal_declared_clock(self):
  rows=self.records();rows[0]['value']['minimum_ready_sim_time']=0.
  with patch.object(a,'chain',return_value=rows),self.assertRaisesRegex(AssertionError,'reference completion availability'):a.journal(Path('.'),generative=False)

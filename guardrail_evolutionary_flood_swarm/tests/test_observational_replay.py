"""Pure observation-clock derivation tests; no model or process policy calls."""
import copy
import importlib.util
from pathlib import Path
import unittest

PROJECT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('observational_replay_test_helper',PROJECT/'scripts/derive_observational_bank.py')
deriver=importlib.util.module_from_spec(spec);spec.loader.exec_module(deriver)


class ObservationClockTests(unittest.TestCase):
    def test_late_poll_receipt_preserves_physical_timestamp_response_and_usage(self):
        original={'available_sim_time':41.19857300200238,'context_sha256':'fixture-context',
                  'completion':{'raw':'synthetic fixture','prompt_tokens':10,'completion_tokens':4,
                                'completed_monotonic':9999.},'error':None}
        untouched=copy.deepcopy(original)
        result=deriver.observed_record(original,{'ready_time':41.3},180.,.1)
        self.assertEqual(result['available_sim_time'],41.3)
        self.assertEqual(result['physical_available_sim_time'],original['available_sim_time'])
        self.assertEqual(result['observed_collection']['tick'],413)
        self.assertEqual(result['completion'],original['completion']);self.assertEqual(original,untouched)

    def test_terminal_collection_never_becomes_executable_at_horizon(self):
        for physical in (15.,180.,181.):
            original={'available_sim_time':physical,'completion':{'raw':'synthetic'},'error':None}
            result=deriver.observed_record(original,{'ready_time':None,'terminal_collection_time':180.,
                'terminal_or_inactive_agent':True},180.,.1)
            self.assertGreater(result['available_sim_time'],180.)
            self.assertEqual(result['physical_available_sim_time'],physical)
            self.assertEqual(result['observed_collection'],{'phase':'terminal_drain','time':180.,'tick':1800})
        with self.assertRaisesRegex(ValueError,'terminal collection receipt'):
            deriver.observed_record(original,{'ready_time':None},180.,.1)

    def test_noncausal_or_off_tick_receipt_is_rejected(self):
        record={'available_sim_time':10.11,'completion':{},'error':None}
        with self.assertRaisesRegex(ValueError,'before physical'):
            deriver.observed_record(record,{'ready_time':10.1},180.,.1)
        with self.assertRaisesRegex(ValueError,'physics boundary'):
            deriver.observed_record(record,{'ready_time':10.25},180.,.1)


if __name__=='__main__':unittest.main()

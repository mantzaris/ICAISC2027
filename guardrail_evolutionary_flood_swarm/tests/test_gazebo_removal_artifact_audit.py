"""Adversarial artifact checks only; no native simulator import/execution."""
import copy, importlib.util, json, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('removal_audit',ROOT/'analysis/audit_gazebo_host_removal_v4.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
class RemovalArtifactAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m=audit.read(ROOT/audit.MANIFEST);row=m['rows'][0]
        cls.contract=audit.read(ROOT/m['raw_directory']/'captured/contract.json')['case_specs'][row['case']]
        folder=ROOT/row['native_run_paths'][0]
        cls.records=audit.lines(folder/'native_trace.jsonl');cls.initial=audit.read(folder/'initial_config.json')
    def test_closed_artifacts_reconcile(self):
        self.assertEqual(len(audit.verify_native(self.records,self.contract,self.initial)),80)
    def test_paused_clock_change_rejected(self):
        records=copy.deepcopy(self.records)
        next(r for r in records if r.get('event')=='paused_removal_audit')['sim_time']+=.01
        with self.assertRaises(ValueError):audit.verify_native(records,self.contract,self.initial)
    def test_removed_actuator_hidden_in_microstep_rejected(self):
        records=copy.deepcopy(self.records)
        step=next(r for r in records if r.get('status')=='stepped' and r['iterations']==60)
        step['microstates'][3]['actuator']['h1']={}
        with self.assertRaisesRegex(ValueError,'removed host'):audit.verify_native(records,self.contract,self.initial)
    def test_missing_request_and_extra_native_tick_rejected(self):
        records=copy.deepcopy(self.records)
        del records[0]
        with self.assertRaises(ValueError):audit.verify_native(records,self.contract,self.initial)
        records=copy.deepcopy(self.records)
        step=next(r for r in records if r.get('status')=='stepped')
        step['iterations']+=1
        with self.assertRaisesRegex(ValueError,'clock'):audit.verify_native(records,self.contract,self.initial)
if __name__=='__main__':unittest.main()

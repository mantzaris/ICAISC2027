"""Synthetic arithmetic/integrity fixtures; never GPU or research evidence."""
import hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path
PATH=Path(__file__).resolve().parents[1]/'analysis/audit_process_gate.py'
spec=importlib.util.spec_from_file_location('process_gate_audit_test',PATH)
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

class ProcessGateAuditTests(unittest.TestCase):
    def test_half_open_intervals_and_invalid_order(self):
        self.assertEqual(audit.interval_peak([(0,1),(1,2),(0.5,1.5),(1,1)]),2)
        with self.assertRaises(AssertionError):audit.interval_peak([(2,1)])
    def test_interpolated_percentiles_and_missing_not_zero(self):
        self.assertEqual(audit.quantiles([1,5,9])['p50'],5)
        self.assertAlmostEqual(audit.quantiles([1,5,9])['p95'],8.6)
        self.assertIsNone(audit.quantiles([])['p95'])
    def test_artifact_mutation_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            p=Path(name);(p/'record.json').write_text('{"tokens":9}')
            expected=hashlib.sha256((p/'record.json').read_bytes()).hexdigest()
            (p/'manifest.json').write_text(json.dumps({'artifact_sha256':{'record.json':expected}}))
            self.assertEqual(audit.verify_artifacts(p)[1],1)
            (p/'record.json').write_text('{"tokens":8}')
            with self.assertRaises(AssertionError):audit.verify_artifacts(p)
    def test_motion_distinguishes_displacement_from_sampled_path(self):
        result=audit.sampled_motion({'h0':[0,0]},[{'time':1,'bodies':{'h0':[3,4]}},{'time':2,'bodies':{'h0':[0,0]}}])
        self.assertEqual(result['hosts']['h0']['endpoint_displacement_m'],0)
        self.assertEqual(result['hosts']['h0']['sampled_chord_sum_lower_bound_m'],10)
        with self.assertRaises(AssertionError):audit.sampled_motion({'h0':[0,0]},[{'time':1,'bodies':{'h0':[3,4]}},{'time':1,'bodies':{'h0':[0,0]}}])
if __name__=='__main__':unittest.main()

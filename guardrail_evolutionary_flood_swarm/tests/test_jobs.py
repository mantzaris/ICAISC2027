from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from gprme.jobs import JobSpec, JobStore
from gprme.protocol import require_frozen, ProtocolNotReady, validate_workload

COST = {'gpu_seconds': 2, 'requests': 1, 'input_tokens': 10, 'output_tokens': 4}


def spec():
    return JobSpec('FIXED_LLM', 'FIXTURE', 'w0', 0, 0, 0, 'reference', 'calibrated',
                   'genome-fixture', 'draft-fixture', 'model-fixture', 'tokenizer-fixture', 'source-fixture')


class JobTests(unittest.TestCase):
    def test_atomic_completion_and_no_duplicate_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            store, job = JobStore(directory), spec()
            attempt = store.begin(job)
            with self.assertRaises(RuntimeError):
                store.begin(job, retry_infrastructure=True)
            store.finish(job, attempt, {'completion': 0}, COST, policy_failure='budget exhausted')
            self.assertIsNone(store.begin(job))
            self.assertEqual(store.result(job)['outcome'], 'policy_failure')
            self.assertEqual(store.cost_totals(job), COST)

    def test_retry_keeps_failed_attempt_cost(self):
        with tempfile.TemporaryDirectory() as directory:
            store, job = JobStore(directory), spec()
            first = store.begin(job)
            store.infrastructure_failure(job, first, 'fixture network loss', COST)
            with self.assertRaisesRegex(RuntimeError, 'explicit'):
                store.begin(job)
            second = store.begin(job, retry_infrastructure=True)
            store.finish(job, second, {'completion': .2}, COST)
            self.assertEqual(store.cost_totals(job), {k: 2 * v for k, v in COST.items()})
            with self.assertRaises(RuntimeError):
                store.finish(job, first, {}, COST)

    def test_explicit_tuning_namespace_and_nonretryable_execution_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            store=JobStore(directory);job=replace(spec(),suite='DEVELOPMENT_TUNING')
            attempt=store.begin(job)
            store.execution_failure(job,attempt,'fixture implementation defect',COST,classification='execution_failed')
            self.assertEqual(store.cost_totals(job),COST)
            for retry in (False,True):
                with self.assertRaisesRegex(RuntimeError,'unresolved'):store.begin(job,retry_infrastructure=retry)
            with self.assertRaises(RuntimeError):store.finish(job,attempt,{'completion':0},COST)
            self.assertFalse((Path(directory)/job.key/'complete.json').exists())
        with tempfile.TemporaryDirectory() as directory:
            store=JobStore(directory);job=spec();attempt=store.begin(job)
            with self.assertRaises(ValueError):store.execution_failure(job,attempt,'wrong classification',COST,classification='policy_failure')
    def test_result_checksum(self):
        with tempfile.TemporaryDirectory() as directory:
            store, job = JobStore(directory), spec()
            attempt = store.begin(job)
            store.finish(job, attempt, {'completion': .2}, COST)
            (Path(directory) / job.key / 'result.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'checksum'):
                store.begin(job)

    def test_crash_after_result_before_completion_recovers(self):
        with tempfile.TemporaryDirectory() as directory:
            store, job = JobStore(directory), spec()
            attempt = store.begin(job)
            path = Path(directory) / job.key
            (path / 'result.json').write_text(json.dumps({'job_key': job.key, 'attempt': attempt,
                'metrics': {'completion': .2}, 'costs': COST, 'policy_failure': None, 'outcome': 'completed'}))
            self.assertIsNone(store.begin(job))
            self.assertEqual(store.cost_totals(job), COST)

    def test_confirmatory_gate_rejects_draft(self):
        with tempfile.TemporaryDirectory() as directory:
            store = JobStore(directory)
            with self.assertRaises(ValueError):
                store.begin(replace(spec(), suite='STRESS_TEST'))
            with self.assertRaises(ProtocolNotReady):
                require_frozen({'status': 'frozen'})

    def test_planning_workload_arithmetic(self):
        project = Path(__file__).resolve().parents[1]
        self.assertEqual(validate_workload(json.loads((project / 'protocol_draft.json').read_text())), 507936)


if __name__ == '__main__':
    unittest.main()

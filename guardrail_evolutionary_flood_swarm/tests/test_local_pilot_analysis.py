"""Explicit synthetic fixtures test analysis arithmetic, never GPU evidence."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from gprme.schema import canonical, plan

location = Path(__file__).resolve().parents[1]/'analysis/analyze_local_pilot.py'
spec = importlib.util.spec_from_file_location('analyze_local_pilot', location)
analysis = importlib.util.module_from_spec(spec); spec.loader.exec_module(analysis)


def fixture():
    # Origin mimics the wire format solely inside this synthetic unit fixture.
    raw = canonical(plan(0, ('sample', [])))
    response = {'usage': {'prompt_tokens': 100, 'completion_tokens': 20},
                'choices': [{'message': {'content': raw}, 'finish_reason': 'stop'}]}
    record = {'request_id': 'synthetic-1', 'origin': 'vllm', 'kind': 'runtime',
              'status': 'completed', 'start_wall': 1., 'dispatch_wall': 1.5, 'end_wall': 4.,
              'server_request': True, 'response': response, 'prompt_tokens': 100,
              'completion_tokens': 20, 'malformed': False, 'truncated': False}
    lifecycle = [{'event': 'submitted', 'request_id': 'synthetic-1', 'monotonic': 1., 'context': {}},
                 {'event': 'dispatch_intent', 'request_id': 'synthetic-1', 'monotonic': 2.}]
    return record, lifecycle


class LocalPilotAnalysisTests(unittest.TestCase):
    def test_raw_usage_and_client_queue_components(self):
        record, lifecycle = fixture()
        rows, generated = analysis.audit_requests([record], lifecycle)
        self.assertEqual(rows[0]['end_to_end_seconds'], 3)
        self.assertEqual(rows[0]['worker_queue_seconds'], .5)
        self.assertEqual(rows[0]['pre_http_seconds'], 1)
        self.assertEqual(rows[0]['http_elapsed_seconds'], 2)
        self.assertEqual(generated, {'sample': 1})
        summary = analysis.summarize_requests(rows)
        self.assertEqual(summary['runtime']['prompt_tokens']['sum'], 100)
        self.assertEqual(summary['mutation']['attempts'], 0)

    def test_copied_usage_and_duplicate_requests_cannot_pass_audit(self):
        record, lifecycle = fixture()
        record['prompt_tokens'] = 101
        with self.assertRaises(analysis.AuditError): analysis.audit_requests([record], lifecycle)
        record['prompt_tokens'] = 100
        with self.assertRaises(analysis.AuditError): analysis.audit_requests([record, record], lifecycle)

    def test_truncation_retains_all_usage_and_is_not_execution(self):
        record, lifecycle = fixture()
        record['response']['choices'][0]['finish_reason'] = 'length'; record['truncated'] = True
        rows, _ = analysis.audit_requests([record], lifecycle)
        self.assertTrue(rows[0]['truncated'])
        self.assertEqual(rows[0]['completion_tokens'], 20)
        self.assertIsNone(rows[0]['reported_rejected'])

    def test_failed_response_usage_is_retained_and_timeout_usage_unknown(self):
        record, lifecycle = fixture()
        record['status'] = 'request_failed'
        rows, _ = analysis.audit_requests([record], lifecycle)
        self.assertTrue(rows[0]['usage_known'])
        self.assertEqual(analysis.summarize_requests(rows)['runtime']['known_prompt_tokens_all_attempts'], 100)
        del record['response']; del record['prompt_tokens']; del record['completion_tokens']
        rows, _ = analysis.audit_requests([record], lifecycle)
        self.assertFalse(rows[0]['usage_known'])
        self.assertIsNone(rows[0]['prompt_tokens'])
        self.assertEqual(analysis.summarize_requests(rows)['runtime']['server_requests_with_unknown_usage'], 1)

    def test_admitted_and_completed_primitive_plans_have_distinct_counts(self):
        events = [
            {'kind': 'request_attempted', 'request_id': 'r1'},
            {'kind': 'request_attempted', 'request_id': 'r2'},
            {'kind': 'plan_admitted', 'request_id': 'r1', 'agent': 'a0', 'plan': plan(0, ('sample', []), ('wait', []))},
            {'kind': 'primitive_executed', 'agent': 'a0', 'op': 'sample'},
            {'kind': 'primitive_executed', 'agent': 'a0', 'op': 'wait'},
            {'kind': 'plan_admitted', 'request_id': 'r2', 'agent': 'a0', 'plan': plan(0, ('move', [3, 4]))},
            {'kind': 'plan_rejected', 'agent': 'a0', 'reason': 'expired'},
        ]
        metrics = {'decision_requests': 2, 'plan_rejections': 1, 'valid_tasks': 0}
        result = analysis.audit_events(events, metrics)
        self.assertEqual(result['admitted_plans'], 2)
        self.assertEqual(result['plans_with_completed_primitive'], 1)
        self.assertEqual(sum(result['completed_primitive_counts'].values()), 2)

    def test_checksum_mutation_blocks_result_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp); artifact = directory/'test.json'
            artifact.write_text('{"synthetic":true}')
            manifest = {'status': 'synthetic_fixture', 'confirmatory': False,
                        'artifact_sha256': {'test.json': analysis.sha256(artifact)}}
            (directory/'manifest.json').write_text(json.dumps(manifest))
            analysis.verify_directory(directory)
            artifact.write_text('{"synthetic":false}')
            with self.assertRaises(analysis.AuditError): analysis.verify_directory(directory)

    def test_missing_power_bins_remain_missing(self):
        rows = analysis.compact_telemetry([{'wall_seconds': 1, 'memory_used_bytes': 2**30, 'power_mw': None},
                                          {'wall_seconds': 2, 'memory_used_bytes': 2**31, 'power_mw': None}], 'synthetic', bins=1)
        self.assertEqual(rows[0]['memory_mean_gib'], 1.5)
        self.assertEqual(rows[0]['memory_peak_gib'], 2)
        self.assertIsNone(rows[0]['power_mean_w'])


if __name__ == '__main__':
    unittest.main()

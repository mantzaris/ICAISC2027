"""Regression tests for immutable terminal mutation evidence; no live model."""
import importlib.util
import io
import json
import os
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch
from gprme.evidence import DurableRecords, recover
from gprme.schema import DEFAULT_GENOME, compile_genome

if os.environ.get('GPRME_MUTATION_DRAFT'):
    spec = importlib.util.spec_from_file_location('gprme._mutation_settlement_draft', os.environ['GPRME_MUTATION_DRAFT'])
    mutation = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mutation)
else:
    import gprme.mutation as mutation


class Tokenizer:
    def apply_chat_template(self, *args, **kwargs):
        return [1] * 10


class MutationSettlementTests(unittest.TestCase):
    def envelope(self, content=None):
        return {'choices': [{'message': {'content': json.dumps(DEFAULT_GENOME) if content is None else content},
                             'finish_reason': 'stop'}],
                'usage': {'prompt_tokens': 10, 'completion_tokens': 100}}

    def run_attempt(self, *, envelope=None, transport_error=None, allocator=None):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'records.jsonl'
            adapter = mutation.ModelMutation('http://localhost:8000', 'model', 'revision', Tokenizer(),
                    'revision', allocator or (lambda _: {'gpu_seconds': 2.5, 'allocation_basis': 'test allocation'}),
                    run_id='fixture',journal_dir=Path(folder)/'adapter')
            adapter.raw_records = DurableRecords(path)
            error, proposal = None, None
            try:
                response = io.BytesIO(json.dumps(self.envelope() if envelope is None else envelope).encode())
                with patch.object(mutation, 'urlopen', return_value=response, side_effect=transport_error):
                    proposal = adapter(None, 0, random.Random(0))
            except Exception as caught:
                error = caught
            finally:
                adapter.raw_records.close()
                adapter.close()
            result = recover(path)
            self.assertEqual(result['invalid_lines'], 0)
            self.assertEqual(len(result['records']), 1)
            return result['records'][0], proposal, error

    def test_immutable_record_contains_final_usage_and_allocation(self):
        record, proposal, error = self.run_attempt()
        self.assertIsNone(error)
        self.assertEqual(record['prompt_tokens'], 10)
        self.assertEqual(record['completion_tokens'], 100)
        self.assertEqual(record['accounting'], {'gpu_seconds': 2.5, 'allocation_basis': 'test allocation'})
        self.assertEqual(record['raw_completion'], proposal['raw'])
        self.assertEqual(compile_genome(proposal['raw']), DEFAULT_GENOME)
        self.assertEqual(record, proposal['metadata'])

    def test_allocator_programming_failure_keeps_response_and_usage(self):
        def broken(_):
            raise ValueError('test accounting defect')
        record, proposal, error = self.run_attempt(allocator=broken)
        self.assertIsInstance(error, ValueError)
        self.assertIsNone(proposal)
        self.assertEqual(record['failure_classification'], 'execution_failed')
        self.assertEqual(record['failure_phase'], 'allocate_cost')
        self.assertEqual(record['completion_tokens'], 100)
        self.assertEqual(record['response'], self.envelope())

    def test_assertions_propagate_as_correctness_failures(self):
        record, _, error = self.run_attempt(transport_error=AssertionError('test invariant'))
        self.assertIsInstance(error, AssertionError)
        self.assertEqual(record['failure_classification'], 'correctness_failed')
        self.assertNotEqual(record['status'], 'infrastructure_failure')

    def test_transport_oserror_remains_infrastructure(self):
        record, _, error = self.run_attempt(transport_error=OSError('test outage'))
        self.assertIsInstance(error, OSError)
        self.assertEqual(record['status'], 'infrastructure_failure')
        self.assertEqual(record['failure_classification'], 'infrastructure_failed')
        self.assertTrue(record['server_request'])

    def test_bad_server_envelope_keeps_raw_response_and_stops(self):
        record, _, error = self.run_attempt(envelope={'unexpected': 'fixture'})
        self.assertIsInstance(error, KeyError)
        self.assertEqual(record['response'], {'unexpected': 'fixture'})
        self.assertEqual(record['failure_classification'], 'execution_failed')
        self.assertEqual(record['failure_phase'], 'parse_response')

    def test_malformed_model_text_is_still_budgeted_invalid_genome(self):
        record, proposal, error = self.run_attempt(envelope=self.envelope('{malformed genome'))
        self.assertIsNone(error)
        self.assertEqual(record['status'], 'completed')
        self.assertEqual(proposal['gpu_seconds'], 2.5)
        with self.assertRaises(ValueError):
            compile_genome(proposal['raw'])

    def test_invalid_measured_cost_retains_usage_and_accounting_error(self):
        record, _, error = self.run_attempt(allocator=lambda _: {'gpu_seconds': -1, 'allocation_basis': 'bad'})
        self.assertIsInstance(error, ValueError)
        self.assertEqual(record['status'], 'accounting_error')
        self.assertEqual(record['failure_classification'], 'execution_failed')
        self.assertEqual(record['completion_tokens'], 100)


if __name__ == '__main__':
    unittest.main()

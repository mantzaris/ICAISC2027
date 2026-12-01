import io
import json
import random
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from gprme.mutation import ModelMutation
from gprme.schema import DEFAULT_GENOME, compile_genome


class TokenizerFixture:
    def __init__(self, count=10):
        self.count = count
    def apply_chat_template(self, *args, **kwargs):
        return [1] * self.count


class MutationTests(unittest.TestCase):
    def adapter(self, **kwargs):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        adapter=ModelMutation('http://localhost:8000', 'model', 'requested-revision',
                             TokenizerFixture(**kwargs), 'tokenizer-revision',
                             lambda record: {'gpu_seconds': 3, 'allocation_basis': 'explicit synthetic fixture'},
                             run_id='fixture',journal_dir=Path(folder.name)/'mutation')
        self.addCleanup(adapter.close)
        return adapter

    def response(self, reason='stop'):
        return io.BytesIO(json.dumps({'choices': [{'message': {'content': json.dumps(DEFAULT_GENOME)}, 'finish_reason': reason}],
                                      'usage': {'prompt_tokens': 10, 'completion_tokens': 100}}).encode())

    def test_actual_transport_record_and_revision_honesty(self):
        adapter = self.adapter()
        with patch('gprme.mutation.urlopen', return_value=self.response()) as transport:
            proposal = adapter(None, 0, random.Random(0))
        self.assertEqual(compile_genome(proposal['raw']), DEFAULT_GENOME)
        self.assertEqual(proposal['gpu_seconds'], 3)
        self.assertEqual(transport.call_count, 1)
        self.assertFalse(proposal['metadata']['revision_verified_by_adapter'])
        self.assertEqual(proposal['metadata']['kind'], 'mutation')

    def test_truncation_is_an_invalid_budgeted_proposal(self):
        adapter = self.adapter()
        with patch('gprme.mutation.urlopen', return_value=self.response('length')):
            proposal = adapter(None, 0, random.Random(0))
        with self.assertRaises(ValueError):
            compile_genome(proposal['raw'])
        self.assertEqual(proposal['gpu_seconds'], 3)
        self.assertIn('raw_completion', proposal['metadata'])

    def test_oversized_prompt_never_silently_truncates(self):
        with patch('gprme.mutation.urlopen') as transport:
            proposal = self.adapter(count=3073)(None, 0, random.Random(0))
        self.assertEqual(transport.call_count, 0)
        self.assertFalse(proposal['metadata']['server_request'])
        with self.assertRaises(ValueError):
            compile_genome(proposal['raw'])

    def test_transport_error_is_retained_and_not_mocked(self):
        adapter = self.adapter()
        with patch('gprme.mutation.urlopen', side_effect=OSError('fixture outage')):
            with self.assertRaises(OSError):
                adapter(None, 0, random.Random(0))
        self.assertEqual(adapter.raw_records[0]['status'], 'infrastructure_failure')


if __name__ == '__main__':
    unittest.main()

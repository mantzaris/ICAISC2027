import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from gprme.cli import main


class CliFailureTests(unittest.TestCase):
    def test_invariant_failure_is_retained_and_not_retryable_infrastructure(self):
        def fail(engine):
            engine.emit('before_fault',proof='retained')
            raise AssertionError('injected invariant failure')
        with tempfile.TemporaryDirectory() as tmp, patch('gprme.cli.Engine.run',fail):
            output=Path(tmp)/'attempt'
            with self.assertRaisesRegex(AssertionError,'injected'):
                main(['episode','--out',str(output)])
            manifest=json.loads((output/'manifest.json').read_text())
            self.assertEqual(manifest['status'],'correctness_failed')
            self.assertFalse(manifest['retry_eligible'])
            metrics=json.loads((output/'metrics.json').read_text())
            self.assertEqual(metrics['structural_violations'],1)
            with gzip.open(output/'events.jsonl.gz','rt') as stream:
                events=[json.loads(line) for line in stream]
            self.assertTrue(any(e['kind']=='before_fault' for e in events))
            self.assertTrue(any(e['kind']=='episode_aborted' for e in events))
            self.assertIn('events.jsonl.gz',manifest['artifact_sha256'])

    def test_programming_failure_is_not_silently_retried(self):
        with tempfile.TemporaryDirectory() as tmp, patch('gprme.cli.Engine.run',side_effect=ValueError('programming error')):
            output=Path(tmp)/'attempt'
            with self.assertRaises(ValueError): main(['episode','--out',str(output)])
            manifest=json.loads((output/'manifest.json').read_text())
            self.assertEqual(manifest['status'],'execution_failed')
            self.assertFalse(manifest['retry_eligible'])


if __name__=='__main__': unittest.main()

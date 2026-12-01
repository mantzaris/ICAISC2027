import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from gprme.evidence import DurableRecords, recover

class EvidenceTests(unittest.TestCase):
    def test_snapshot_and_no_destructive_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'records.jsonl'; record={'items':[1]}
            sink=DurableRecords(p); sink.append(record); record['items'].append(2)
            self.assertEqual(sink[0], {'items':[1]}); sink.close()
            self.assertEqual(recover(p)['records'], [{'items':[1]}])
            with self.assertRaises(FileExistsError): DurableRecords(p)

    def test_abrupt_process_exit_preserves_prior_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'abrupt.jsonl'
            code='from gprme.evidence import DurableRecords; import os,sys; s=DurableRecords(sys.argv[1]); s.append({"completed":1}); os._exit(17)'
            run=subprocess.run([sys.executable,'-c',code,str(p)])
            self.assertEqual(run.returncode,17)
            self.assertEqual(recover(p)['records'],[{'completed':1}])
            with p.open('a') as f: f.write('{"interrupted":')
            result=recover(p)
            self.assertEqual(result['invalid_lines'],1)
            self.assertEqual(result['records'],[{'completed':1}])
            with p.open('ab') as f: f.write(b'\n{"utf8":"\xe2')
            self.assertEqual(recover(p)['invalid_lines'],2)

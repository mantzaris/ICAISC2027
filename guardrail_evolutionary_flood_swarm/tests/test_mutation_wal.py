"""Actual process-loss boundary and immutable mutation dispatch settlement."""
import hashlib
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from gprme.mutation import ModelMutation,audit_mutation_journal
from gprme.schema import DEFAULT_GENOME

class Tokenizer:
    def apply_chat_template(self,*args,**kwargs):return [1]*10

class MutationWALTests(unittest.TestCase):
    def test_dispatch_and_terminal_bind_exact_body_and_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'journal'
            adapter=ModelMutation('http://127.0.0.1:8000','fixture','rev',Tokenizer(),'rev',lambda r:{'gpu_seconds':1,'allocation_basis':'synthetic'},run_id='fixture',journal_dir=directory)
            response={'choices':[{'message':{'content':json.dumps(DEFAULT_GENOME)},'finish_reason':'stop'}], 'usage':{'prompt_tokens':10,'completion_tokens':100}}
            try:
                with patch('gprme.mutation.urlopen',return_value=io.BytesIO(json.dumps(response).encode())) as http:proposal=adapter(None,0,random.Random(0))
            finally:adapter.close()
            rows=[json.loads(line) for line in (directory/'lifecycle.jsonl').read_text().splitlines()]
            self.assertEqual([r['event'] for r in rows],['submitted','dispatch_intent','terminal'])
            self.assertEqual(len({r['attempt_id'] for r in rows}),1)
            body=http.call_args.args[0].data
            self.assertEqual(rows[1]['request_body'].encode(),body)
            self.assertEqual(rows[1]['request_body_sha256'],hashlib.sha256(body).hexdigest())
            self.assertEqual(rows[2]['record']['accounting']['gpu_seconds'],1)
            self.assertEqual(audit_mutation_journal(directory)['status'],'settled')
            with self.assertRaises(FileExistsError):ModelMutation('http://127.0.0.1:8000','fixture','rev',Tokenizer(),'rev',lambda r:{},run_id='fixture',journal_dir=directory)

    def test_process_loss_after_fsynced_dispatch_is_unknown_not_zero_cost(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'journal'
            code='''
import os,sys,random
from unittest.mock import patch
from gprme.mutation import ModelMutation
class Tokenizer:
 def apply_chat_template(self,*args,**kwargs):return [1]*10
adapter=ModelMutation('http://127.0.0.1:8000','fixture','rev',Tokenizer(),'rev',lambda r:{},run_id='fixture',journal_dir=sys.argv[1])
with patch('gprme.mutation.urlopen',side_effect=lambda *args,**kwargs:os._exit(19)):
 adapter(None,0,random.Random(0))
'''
            result=subprocess.run([sys.executable,'-c',code,str(directory)])
            self.assertEqual(result.returncode,19)
            status=audit_mutation_journal(directory)
            self.assertEqual(status['status'],'requires_inspection')
            self.assertEqual(status['http_dispatch_intents'],1)
            self.assertEqual(status['terminal_records'],0)
            self.assertEqual(len(status['unsettled_dispatch_attempts']),1)
            self.assertFalse(status['automatic_retry_allowed'])
            self.assertNotIn('gpu_seconds',status)

    def test_settled_transport_failure_preserves_unknown_upstream_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'journal'
            adapter=ModelMutation('http://127.0.0.1:8000','fixture','rev',Tokenizer(),'rev',lambda r:{},run_id='fixture',journal_dir=directory)
            try:
                with patch('gprme.mutation.urlopen',side_effect=TimeoutError('fixture timeout')):
                    with self.assertRaises(TimeoutError):adapter(None,0,random.Random(0))
            finally:adapter.close()
            status=audit_mutation_journal(directory)
            self.assertEqual(status['terminal_records'],1)
            self.assertEqual(status['status'],'requires_inspection')
            self.assertEqual(len(status['upstream_work_unknown_attempts']),1)
            self.assertFalse(status['automatic_retry_allowed'])

if __name__=='__main__':unittest.main()

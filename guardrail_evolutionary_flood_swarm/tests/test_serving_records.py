import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from gprme.serving import VLLMBackend
from gprme.schema import DEFAULT_GENOME, plan, canonical

class Tokenizer:
    def apply_chat_template(self,*args,**kwargs): return [1]*100

def actor_context(**values):
    return {'time':0,'host':{'id':'h0'},'map':{'gateways':{}},'neighbors':[], 'observations':[], 'tasks':[], **values}

class ServingRecordTests(unittest.TestCase):
    def backend(self):
        b=VLLMBackend.__new__(VLLMBackend)
        b.tokenizer=Tokenizer(); b.genome=DEFAULT_GENOME; b.model='test'; b.endpoint='http://127.0.0.1:8000'; b.seed=0; b.raw_records=[]; b.lifecycle_records=[]
        return b
    def test_transport_failure_retains_context_and_attempt(self):
        b=self.backend()
        with patch('gprme.serving.urlopen',side_effect=TimeoutError('timeout')):
            with self.assertRaises(TimeoutError): b._generate(actor_context(private=1),'r-1',0)
        self.assertEqual(len(b.raw_records),1)
        self.assertEqual(b.raw_records[0]['status'],'request_failed')
        self.assertTrue(b.raw_records[0]['server_request'])
        self.assertEqual(b.raw_records[0]['context'],actor_context(private=1))
        self.assertEqual(b.lifecycle_records[0]['event'],'dispatch_intent')
    def test_success_keeps_usage_even_for_truncation(self):
        import io
        b=self.backend()
        envelope={'choices':[{'message':{'content':canonical(plan(0,('wait',[])))},'finish_reason':'length'}], 'usage':{'prompt_tokens':100,'completion_tokens':192}}
        with patch('gprme.serving.urlopen',return_value=io.BytesIO(json.dumps(envelope).encode())):
            result=b._generate(actor_context(),'r-1',0)
        self.assertEqual(result.completion_tokens,192)
        self.assertTrue(b.raw_records[0]['truncated'])
        self.assertEqual(b.raw_records[0]['status'],'completed')

    def test_process_loss_at_http_boundary_retains_request_intent(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = """
import os,sys
from pathlib import Path
from unittest.mock import patch
from gprme.serving import VLLMBackend
from gprme.schema import DEFAULT_GENOME
from gprme.evidence import DurableRecords
class Tokenizer:
    def apply_chat_template(self,*a,**k): return [1]*100
b=VLLMBackend.__new__(VLLMBackend)
b.tokenizer=Tokenizer(); b.genome=DEFAULT_GENOME; b.model='TEST_FIXTURE'
b.endpoint='http://127.0.0.1:8000'; b.seed=0
b.raw_records=DurableRecords(Path(sys.argv[1])/'terminal.jsonl')
b.lifecycle_records=DurableRecords(Path(sys.argv[1])/'intent.jsonl')
with patch('gprme.serving.urlopen',side_effect=lambda *a,**k:os._exit(17)):
    b._generate({'private_actor':'a0','time':0,'host':{'id':'h0'},'map':{'gateways':{}},'neighbors':[], 'observations':[], 'tasks':[]},'r-1',0)
"""
            result=subprocess.run([sys.executable,'-c',code,tmp])
            self.assertEqual(result.returncode,17)
            intent=json.loads((Path(tmp)/'intent.jsonl').read_text())
            self.assertEqual(intent['event'],'dispatch_intent')
            self.assertEqual(json.loads(intent['request']['messages'][1]['content']),actor_context(private_actor='a0'))
            self.assertEqual((Path(tmp)/'terminal.jsonl').read_text(),'')

import json
import unittest
from unittest.mock import patch
from gprme.serving import VLLMBackend
from gprme.schema import DEFAULT_GENOME, plan, canonical

class Tokenizer:
    def apply_chat_template(self,*args,**kwargs): return [1]*100

class ServingRecordTests(unittest.TestCase):
    def backend(self):
        b=VLLMBackend.__new__(VLLMBackend)
        b.tokenizer=Tokenizer(); b.genome=DEFAULT_GENOME; b.model='test'; b.endpoint='http://127.0.0.1:8000'; b.seed=0; b.raw_records=[]; b.lifecycle_records=[]
        return b
    def test_transport_failure_retains_context_and_attempt(self):
        b=self.backend()
        with patch('gprme.serving.urlopen',side_effect=TimeoutError('timeout')):
            with self.assertRaises(TimeoutError): b._generate({'private':1},'r-1',0)
        self.assertEqual(len(b.raw_records),1)
        self.assertEqual(b.raw_records[0]['status'],'request_failed')
        self.assertTrue(b.raw_records[0]['server_request'])
        self.assertEqual(b.raw_records[0]['context'],{'private':1})
        self.assertEqual(b.lifecycle_records[0]['event'],'dispatch_intent')
    def test_success_keeps_usage_even_for_truncation(self):
        import io
        b=self.backend()
        envelope={'choices':[{'message':{'content':canonical(plan(0,('wait',[])))},'finish_reason':'length'}], 'usage':{'prompt_tokens':100,'completion_tokens':192}}
        with patch('gprme.serving.urlopen',return_value=io.BytesIO(json.dumps(envelope).encode())):
            result=b._generate({},'r-1',0)
        self.assertEqual(result.completion_tokens,192)
        self.assertTrue(b.raw_records[0]['truncated'])
        self.assertEqual(b.raw_records[0]['status'],'completed')

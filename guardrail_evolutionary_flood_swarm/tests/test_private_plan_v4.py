"""Prospective typed duration choices; no output repair or action selection."""
from copy import deepcopy
import io,json,unittest
from unittest.mock import patch
from gprme.schema import (DEFAULT_GENOME,InvalidPlan,VALIDITY_SECONDS,
    compile_plan_for_context,compile_plan_v4_for_context,private_plan_v4_schema)
from gprme.serving import VLLMBackend
from test_private_plan_contract import context


def proposal(*steps,validity='medium'):
    return {'validity':validity,'requires':[],
        'steps':[{'op':op,'args':args} for op,args in steps] or [{'op':'wait','args':[]}],
        'fallback':'wait'}


class PrivatePlanV4Tests(unittest.TestCase):
    def test_selected_duration_decodes_exactly_from_fractional_submission_time(self):
        import jsonschema
        c=context()
        for label,seconds in VALIDITY_SECONDS.items():
            raw=proposal(('move',['8.25','18']),('sample',[]),('transmit',['g0','$sample']),validity=label)
            before=deepcopy(raw);result=compile_plan_v4_for_context(raw,c,DEFAULT_GENOME)
            self.assertEqual(raw,before)
            self.assertEqual(result['expires'],c['time']+seconds)
            self.assertEqual(result['steps'],raw['steps']);self.assertNotIn('validity',result)
            jsonschema.Draft202012Validator(private_plan_v4_schema(c,DEFAULT_GENOME)).validate(raw)
            later=dict(c,time=c['time']+.3)
            self.assertEqual(compile_plan_v4_for_context(raw,later,DEFAULT_GENOME)['expires'],later['time']+seconds)

    def test_unknown_labels_legacy_numeric_deadlines_and_both_fields_reject(self):
        for label in ('shorter','SHORT','mediumlong','30',30,None,True):
            with self.subTest(label=label),self.assertRaises(InvalidPlan):
                compile_plan_v4_for_context(proposal(validity=label),context(),DEFAULT_GENOME)
        numeric={'expires':43,'requires':[],'steps':[{'op':'wait','args':[]}],'fallback':'wait'}
        self.assertEqual(compile_plan_for_context(numeric,context(),DEFAULT_GENOME),numeric)
        for value in (numeric,dict(numeric,validity='short')):
            with self.assertRaises(InvalidPlan):compile_plan_v4_for_context(value,context(),DEFAULT_GENOME)
        for clock in (-1,float('nan'),float('inf'),True):
            with self.assertRaises(InvalidPlan):compile_plan_v4_for_context(proposal(),dict(context(),time=clock),DEFAULT_GENOME)

    def test_coordinate_precision_is_independent_admission_requirement(self):
        import jsonschema
        c=context();validator=jsonschema.Draft202012Validator(private_plan_v4_schema(c,DEFAULT_GENOME))
        for coordinate in ('0','0.01','9.99','10.05','39.99','40','40.00'):
            value=proposal(('move',[coordinate,'18.2']))
            compile_plan_v4_for_context(value,c,DEFAULT_GENOME);validator.validate(value)
        for coordinate in ('40.01','1.001','01','1e1','+1','-0','8.','NaN'):
            value=proposal(('move',[coordinate,'18']))
            with self.subTest(coordinate=coordinate),self.assertRaises(InvalidPlan):compile_plan_v4_for_context(value,c,DEFAULT_GENOME)
            self.assertFalse(validator.is_valid(value))

    def test_reference_and_reflection_contracts_remain_independent(self):
        for value in (proposal(('transmit',['g0','$sample'])),proposal(('request',['h1','invented'])),
                      proposal(('transmit',['invented','o0']))):
            with self.assertRaises(InvalidPlan):compile_plan_v4_for_context(value,context(),DEFAULT_GENOME)
        value=proposal();value['reflection']={'summary':'Need fresh evidence.','evidence_ids':['o0'],'task_ids':['t0']}
        compile_plan_v4_for_context(value,context(),DEFAULT_GENOME)
        value['reflection']['task_ids']=['foreign']
        with self.assertRaises(InvalidPlan):compile_plan_v4_for_context(value,context(),DEFAULT_GENOME)

    def test_transport_retains_actual_label_and_binds_fixed_mapping(self):
        class Tokenizer:
            def apply_chat_template(self,*args,**kwargs):return [1]*100
        backend=VLLMBackend.__new__(VLLMBackend)
        backend.tokenizer=Tokenizer();backend.genome=DEFAULT_GENOME;backend.model='SYNTHETIC'
        backend.endpoint='http://127.0.0.1:8000';backend.seed=0;backend.raw_records=[];backend.lifecycle_records=[]
        value=proposal(validity='long');raw=json.dumps(value);captured=[]
        def response(request,**kwargs):
            captured.append(json.loads(request.data))
            return io.BytesIO(json.dumps({'choices':[{'message':{'content':raw},'finish_reason':'stop'}],
                'usage':{'prompt_tokens':100,'completion_tokens':31}}).encode())
        with patch('gprme.serving.urlopen',side_effect=response):completion=backend._generate(context(),'r-1',0)
        self.assertEqual(completion.raw,raw)
        self.assertTrue(backend.raw_records[0]['contract_valid'])
        self.assertEqual(completion.request_contract['revision'],'private_plan_v4')
        self.assertEqual(completion.request_contract['duration_choices'],VALIDITY_SECONDS)
        schema=captured[0]['response_format']['json_schema']['schema']
        self.assertEqual(next(iter(schema['properties'])),'validity')
        self.assertEqual(schema['properties']['validity']['enum'],['short','medium','long'])
        self.assertNotIn('expires',schema['properties'])

if __name__=='__main__':unittest.main()

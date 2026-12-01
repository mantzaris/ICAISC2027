"""Generated syntax/admissibility is constrained without scripted action selection."""
from copy import deepcopy
import unittest
try:
    import jsonschema
except ImportError:
    jsonschema = None
from gprme.schema import PLAN_SCHEMA, plan_schema_for_context, ARGUMENT_LIMITS, compile_plan, InvalidPlan, generation_schema, GENOME_SCHEMA, DEFAULT_GENOME, compile_genome


def proposal(op,args,expires=30.):
    return {'expires':expires,'requires':[],'steps':[{'op':op,'args':args}],'fallback':'wait'}


@unittest.skipIf(jsonschema is None,"jsonschema is optional in core; run project .venv for independent schema validation")
class StrictGenerationSchemaTests(unittest.TestCase):
    def setUp(self): self.validator=jsonschema.Draft202012Validator(PLAN_SCHEMA)
    def assertValid(self,value): self.validator.validate(value)
    def assertInvalid(self,value): self.assertFalse(self.validator.is_valid(value),value)

    def test_every_primitive_has_valid_arity_without_choosing_an_action(self):
        examples={'move':['0','40.000'],'sample':[],'inspect':['observation-id'],
                  'request':['peer-id','task-id'],'transmit':['peer-id','observation-id'],
                  'role':['relay'],'spawn':['host-id','analyst'],'retire':[],'wait':[]}
        self.assertEqual(set(examples),set(ARGUMENT_LIMITS))
        for operation,args in examples.items():
            with self.subTest(operation=operation): self.assertValid(proposal(operation,args))

    def test_observed_malformed_argument_shapes_are_excluded(self):
        for operation,args in [('move',[]),('move',['x','y']),('move',['h1']),
                               ('sample',['h0']),('inspect',[]),('request',['peer']),
                               ('transmit',['peer']),('role',[]),('spawn',['host']),
                               ('retire',['h0']),('wait',['0'])]:
            with self.subTest(operation=operation,args=args): self.assertInvalid(proposal(operation,args))

    def test_coordinate_boundaries_and_invalid_numeric_formats(self):
        for coordinate in ['0','0.0','0.123456789','9','10','39.999999','40','40.000']:
            self.assertValid(proposal('move',[coordinate,'20.5']))
        for coordinate in ['1.'+'2'*126,'39.'+'2'*125,'40.'+'0'*125]:
            self.assertValid(proposal('move',[coordinate,'0']))
        for coordinate in ['1.'+'2'*127,'39.'+'2'*126,'40.'+'0'*126]:
            self.assertInvalid(proposal('move',[coordinate,'0']))
        for coordinate in ['-0','-1','40.0001','41','100','nan','inf','1e1','01','+1','.5','1.','x','0\\n']:
            self.assertInvalid(proposal('move',[coordinate,'20.5']))

    def test_arrays_strings_and_extra_permissions_remain_bounded(self):
        self.assertInvalid(proposal('inspect',['o']*9))
        self.assertInvalid(proposal('inspect',['x'*129]))
        self.assertInvalid(proposal('inspect',['']))
        self.assertInvalid(proposal('inspect',[10]))
        self.assertInvalid(proposal('move',[[1],[2]]))
        value=proposal('wait',[]); value['steps']*=5; self.assertInvalid(value)
        value=proposal('wait',[]); value['bypass_guardrail']=True; self.assertInvalid(value)
        value=proposal('wait',[]); value['steps'][0]['permission']='unsafe'; self.assertInvalid(value)
        value=proposal('wait',[]); value['requires']=['x'*129]; self.assertInvalid(value)

    def test_dynamic_validity_window_is_local_and_does_not_mutate_global_schema(self):
        before=deepcopy(PLAN_SCHEMA)
        dynamic=plan_schema_for_context(12.5)
        validator=jsonschema.Draft202012Validator(dynamic)
        for expiry in (22.5,60.,102.5): validator.validate(proposal('wait',[],expiry))
        for expiry in (12.5,22.499,102.501):
            self.assertFalse(validator.is_valid(proposal('wait',[],expiry)))
        self.assertEqual(PLAN_SCHEMA,before)
        for value in (True,-1,float('nan'),float('inf'),'12.5'):
            with self.assertRaises(ValueError): plan_schema_for_context(value)


class PlanCompilerBoundaryTests(unittest.TestCase):
    def test_compiler_enforces_same_coordinate_and_argument_limits(self):
        for coordinate in ['0','0.123','39.999','40.0']:
            self.assertEqual(compile_plan(proposal('move',[coordinate,'10']))['steps'][0]['args'][0],coordinate)
        for operation,args in [('move',['x','y']),('move',['1e1','10']),('move',['40.001','0']),
                               ('sample',['body']),('inspect',['']),('transmit',['peer']),
                               ('role',['x'*129]),('spawn',['host'])]:
            with self.subTest(operation=operation,args=args),self.assertRaises(InvalidPlan):
                compile_plan(proposal(operation,args))

    def test_schema_window_is_per_request_and_engine_still_controls_admission(self):
        before=deepcopy(PLAN_SCHEMA)
        first=plan_schema_for_context(1.5); later=plan_schema_for_context(9.)
        self.assertEqual(first['properties']['expires']['minimum'],11.5)
        self.assertEqual(later['properties']['expires']['minimum'],19.)
        self.assertEqual(PLAN_SCHEMA,before)
        # Primitive compiler has no global clock or hidden engine state. Actual
        # arrival-time rejection remains in Engine, independently of generation.
        self.assertEqual(compile_plan(proposal('wait',[],2.))['expires'],2.)


class DecoderSchemaCopyTests(unittest.TestCase):
    def test_only_schema_string_lengths_are_removed_with_order_and_literals_preserved(self):
        original={'type':'object','properties':{
            'first':{'type':'string','minLength':1,'maxLength':128,'pattern':'x+'},
            'second':{'type':'number','minimum':1,'maximum':128},
            'third':{'type':'array','minItems':1,'maxItems':8,'prefixItems':[{'type':'string','maxLength':5}]}},
            'enum':[{'type':'string','maxLength':7}],
            'default':{'type':'string','maxLength':9}}
        before=deepcopy(original);result=generation_schema(original)
        self.assertEqual(original,before)
        self.assertEqual(list(result['properties']),['first','second','third'])
        self.assertEqual(result['properties']['first'],{'type':'string','pattern':'x+'})
        self.assertEqual(result['properties']['second'],original['properties']['second'])
        self.assertEqual(result['properties']['third']['maxItems'],8)
        self.assertEqual(result['properties']['third']['prefixItems'],[{'type':'string'}])
        self.assertEqual(result['enum'],original['enum']);self.assertEqual(result['default'],original['default'])

    def test_runtime_decoder_omission_does_not_weaken_compiler_admission(self):
        generated=plan_schema_for_context(0)
        inspect=next(branch for branch in generated['properties']['steps']['items']['anyOf']
                     if branch['properties']['op']['enum']==['inspect'])
        self.assertEqual(inspect['properties']['args']['items'],{'type':'string'})
        for value in ['', 'x'*129]:
            with self.assertRaises(InvalidPlan):compile_plan(proposal('inspect',[value]))
        strict=next(branch for branch in PLAN_SCHEMA['properties']['steps']['items']['anyOf']
                    if branch['properties']['op']['enum']==['inspect'])
        self.assertEqual(strict['properties']['args']['items']['maxLength'],128)
        self.assertEqual(generated['properties']['expires']['minimum'],10.)


class DecoderUniqueItemsCompatibilityTests(unittest.TestCase):
    def test_generation_only_uniqueness_omission_keeps_compiler_duplicate_checks(self):
        before=deepcopy(GENOME_SCHEMA);generated=generation_schema(GENOME_SCHEMA)
        self.assertNotIn('uniqueItems',generated['properties']['triggers'])
        self.assertTrue(GENOME_SCHEMA['properties']['triggers']['uniqueItems'])
        self.assertEqual(GENOME_SCHEMA,before)
        duplicate=deepcopy(DEFAULT_GENOME);duplicate['triggers']=['new_task','new_task']
        with self.assertRaisesRegex(ValueError,'duplicate'):compile_genome(duplicate)
        duplicate=deepcopy(DEFAULT_GENOME);duplicate['roles']=['sampler','sampler']
        with self.assertRaisesRegex(ValueError,'duplicate'):compile_genome(duplicate)
        literal={'type':'array','uniqueItems':True,'const':{'type':'array','uniqueItems':True}}
        converted=generation_schema(literal)
        self.assertNotIn('uniqueItems',converted)
        self.assertTrue(converted['const']['uniqueItems'])


if __name__=='__main__': unittest.main()

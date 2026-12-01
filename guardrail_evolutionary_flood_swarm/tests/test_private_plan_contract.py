"""Independent causal plan validation, chronological returns and shared projection."""
from copy import deepcopy
import unittest
from gprme.schema import DEFAULT_GENOME, InvalidPlan, compile_plan_for_context, private_plan_schema, canonical
from gprme.runtime_policy import RuntimePolicy


def context():
    return {'time':12.5,'agent':{'id':'a0','role':'sampler'},'host':{'id':'h0','position':[4,17]},
        'map':{'gateways':{'g0':[5,20],'g1':[35,20]}},
        'neighbors':[{'id':'h1','position':[10,17]}],
        'tasks':[{'id':'t0','x':8,'y':18,'deadline':70}],
        'observations':[{'id':'o0','host':'h0'}],'assertions':[],'sent':[]}


def plan(*steps,expires=43,requires=()):
    return {'expires':expires,'requires':list(requires),'steps':[{'op':op,'args':args} for op,args in steps],'fallback':'wait'}


class PrivatePlanContractTests(unittest.TestCase):
    def assertRejected(self,value,c=None):
        c=c or context()
        with self.assertRaises(InvalidPlan):compile_plan_for_context(value,c,DEFAULT_GENOME)
        try:import jsonschema
        except ImportError:return
        self.assertFalse(jsonschema.Draft202012Validator(private_plan_schema(c,DEFAULT_GENOME)).is_valid(value))

    def test_wait_and_future_gateway_move_then_sample_transmit(self):
        c=context()
        values=[plan(('wait',[])),plan(('move',['32','22']),('sample',[]),('transmit',['g1','$sample']))]
        import jsonschema
        for value in values:
            self.assertEqual(compile_plan_for_context(value,c,DEFAULT_GENOME),value)
            jsonschema.Draft202012Validator(private_plan_schema(c,DEFAULT_GENOME)).validate(value)
        self.assertNotIn('g1',[p['id'] for p in c['neighbors']])

    def test_unknown_task_observation_peer_role_and_precondition_rejected(self):
        for value in [plan(('request',['h1','invented'])),plan(('transmit',['g0','foreign_observation'])),
                      plan(('request',['h99','t0'])),plan(('role',['invented'])),
                      plan(('spawn',['h99','sampler'])),plan(('wait',[]),requires=['foreign'])]:
            with self.subTest(value=value):self.assertRejected(value)

    def test_taskless_context_cannot_request_but_model_can_choose_wait_move_sample(self):
        c=context();c['tasks']=[]
        self.assertRejected(plan(('request',['h1','t0'])),c)
        for value in [plan(('wait',[])),plan(('move',['8','18'])),plan(('sample',[]))]:
            self.assertEqual(compile_plan_for_context(value,c,DEFAULT_GENOME),value)

    def test_sample_handle_requires_an_earlier_sample_and_observation_position(self):
        for value in [plan(('transmit',['g0','$sample'])),plan(('inspect',['$sample']),('sample',[])),
                      plan(('sample',[]),('request',['h1','$sample'])),
                      plan(('sample',[]),('transmit',['$sample','o0'])),
                      plan(('sample',[]),requires=['$sample'])]:self.assertRejected(value)
        value=plan(('sample',[]),('sample',[]),('inspect',['$sample']),('transmit',['g0','$sample','o0']))
        self.assertEqual(compile_plan_for_context(value,context(),DEFAULT_GENOME),value)

    def test_independent_integer_expiry_bounds_include_fractional_context(self):
        for expiry in [42,103,42.5,True,float('nan')]:self.assertRejected(plan(('wait',[]),expires=expiry))
        for expiry in [43,43.0,102]:self.assertEqual(compile_plan_for_context(plan(('wait',[]),expires=expiry),context(),DEFAULT_GENOME)['expires'],expiry)

    def test_optional_reflection_cites_only_submitted_records_and_is_not_a_measurement(self):
        value=plan(('wait',[]));value['reflection']={'summary':'Need another physical source.','evidence_ids':['o0'],'task_ids':['t0']}
        self.assertEqual(compile_plan_for_context(value,context(),DEFAULT_GENOME),value)
        import jsonschema
        jsonschema.Draft202012Validator(private_plan_schema(context(),DEFAULT_GENOME)).validate(value)
        for field,ids in [('evidence_ids',['foreign']),('evidence_ids',['$sample']),('task_ids',['foreign'])]:
            bad=deepcopy(value);bad['reflection'][field]=ids;self.assertRejected(bad)
        bad=deepcopy(value);bad['reflection']['summary']='x'*65
        with self.assertRaises(InvalidPlan):compile_plan_for_context(bad,context(),DEFAULT_GENOME)
        value['reflection']={'summary':'','evidence_ids':[],'task_ids':[]}
        self.assertEqual(compile_plan_for_context(value,context(),DEFAULT_GENOME),value)

    def test_other_context_cannot_authorize_reference_and_inputs_are_not_mutated(self):
        c=context();before=deepcopy(c);genome=deepcopy(DEFAULT_GENOME)
        value=plan(('request',['h1','t0']))
        compile_plan_for_context(value,c,genome);private_plan_schema(c,genome)
        self.assertEqual(c,before);self.assertEqual(genome,DEFAULT_GENOME)
        other=deepcopy(c);other['tasks']=[{'id':'another'}]
        self.assertRejected(value,other)


class ContextProjectionTests(unittest.TestCase):
    class Counter:
        contract_id='explicit_test_byte_count'
        def __call__(self,c):return len(canonical(c).encode())

    def test_whole_records_trim_deterministically_without_mutating_source(self):
        c=context();c['sent']=['h1:o0','g0:o0'];c['assertions']=[{'id':'old','content':'a'*50},{'id':'new','content':'b'*50}]
        c['observations'] += [{'id':'o'+str(i),'host':'h0','content':'x'*80} for i in range(1,9)]
        before=deepcopy(c);policy=RuntimePolicy(DEFAULT_GENOME);counter=self.Counter()
        view,receipt=policy.project_context(c,counter,prompt_cap=600)
        self.assertEqual(c,before);self.assertLessEqual(counter(view),600)
        self.assertEqual(receipt['after_tokens'],counter(view));self.assertTrue(receipt['raw_private_stores_retained'])
        self.assertEqual(receipt['removed_records'][:2],[{'store':'sent','id':'g0:o0','record_sha256':__import__('gprme.schema',fromlist=['digest']).digest('g0:o0')},{'store':'sent','id':'h1:o0','record_sha256':__import__('gprme.schema',fromlist=['digest']).digest('h1:o0')}])
        self.assertEqual(policy.project_context(c,counter,600),(view,receipt))
        for record in view['observations']:self.assertIn(record,c['observations'])
        self.assertEqual(view['tasks'][0]['id'],'t0')

    def test_bare_context_overflow_is_explicit_not_string_truncation(self):
        c=context();c['host']['id']='h'+'x'*500
        with self.assertRaisesRegex(ValueError,'bare actor context'):RuntimePolicy(DEFAULT_GENOME).project_context(c,self.Counter(),100)

import copy,json,unittest
from pathlib import Path
from gprme.search import Search,canonical_hash
from gprme.compact_scope import EDGES,REVISION,protocol,search_scope,fixed_edges
from gprme.aggregate import reference
from gprme.panel_assignment import assignment_for,validate_search_identity
from test_search import PANEL,EDGES as OLD_EDGES,evaluation
ROOT=Path(__file__).resolve().parents[1]

class CompactScopeTests(unittest.TestCase):
    def test_old_search_cannot_silently_accept_small_grid(self):
        with self.assertRaisesRegex(ValueError,'six-bin'):Search('FULL',PANEL,EDGES,1)
        with self.assertRaisesRegex(ValueError,'exactly0.5'):Search('FULL',PANEL,OLD_EDGES,1,archive_revision=REVISION)
        with self.assertRaisesRegex(ValueError,'unknown archive'):Search('FULL',PANEL,EDGES,1,archive_revision='other')

    def test_compact_grid_routes_and_roundtrips(self):
        s=Search('FULL',PANEL,EDGES,7,archive_revision=REVISION)
        propose=lambda p,i,r:{'raw':{'i':i},'gpu_seconds':0,'request_id':str(i)}
        s.run(propose,dict,lambda g,p:evaluation(quality=.2+g['i']/10,recovery=(g['i']%2)*.8),4)
        self.assertEqual(len(s.archive),2);self.assertIn((1,1),s.archive)
        r=Search.from_state(json.loads(json.dumps(s.state_dict())))
        self.assertEqual(canonical_hash(s.state_dict()),canonical_hash(r.state_dict()));self.assertEqual(r.archive_revision,REVISION)

    def test_scalar_truncation_operates_at_compact_population(self):
        s=Search('SCALAR_EVOLUTION',PANEL,EDGES,1,scalar_lambda=.5,population_size=4,archive_revision=REVISION)
        s.run(lambda p,i,r:{'raw':{'i':i},'gpu_seconds':0,'request_id':str(i)},dict,lambda g,p:evaluation(quality=.8-g['i']*.05,recovery=g['i']*.15),6)
        self.assertEqual(len(s.population),4)
        self.assertEqual(sorted(c.genome['i'] for c in s.population.values()),[2,3,4,5])

    def test_prospective_protocol_pin_rejects_other_scope(self):
        ref=reference(ROOT/'configs/compact_study_v1.json');p=protocol(ref)
        self.assertFalse(p['confirmatory']);bad=dict(ref,sha256='0'*64)
        with self.assertRaisesRegex(ValueError,'committed prospective'):protocol(bad)
        e={'schema':'gprme.compact_fixed_edges.v1','status':'prospectively_fixed_not_empirical','evidence_class':'prospective_user_authorized_compact_design','compact_protocol':ref,'edges':EDGES}
        self.assertEqual(fixed_edges(e),EDGES)
        bad=copy.deepcopy(e);bad['edges']['recovery']=[.1]
        with self.assertRaisesRegex(ValueError,'contents'):fixed_edges(bad)
        bad=copy.deepcopy(e);bad['status']='measured_empirical_edges_frozen'
        with self.assertRaisesRegex(ValueError,'masquerade'):fixed_edges(bad)

    def identity(self):
        ref=reference(ROOT/'configs/compact_study_v1.json');p=protocol(ref);a=assignment_for(p['search']['panel_assignment'],'FULL',3100)
        identity={'compact_protocol':ref,'panel_assignment':p['search']['panel_assignment'],'panel_draw_id':'P0','policy_seed':3100,'proposal_limit':6,'method':'FULL','archive_revision':REVISION,'scalar_lambda':.5,'population_size':4,'operator_revision':'training_feedback_target_v5','runtime_contract_revision':'private_plan_v4','timing_mode':'measured_wall_clock','confirmatory':False}
        return identity

    def test_search_count_seed_and_scalar_are_fixed(self):
        good=self.identity();search_scope(good)
        for key,value in [('proposal_limit',7),('policy_seed',3102),('scalar_lambda',.1),('population_size',2),('confirmatory',True),('timing_mode','calibrated')]:
            bad=copy.deepcopy(good);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):search_scope(bad)

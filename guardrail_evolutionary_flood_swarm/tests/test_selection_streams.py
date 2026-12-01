import copy,unittest
from gprme.selection_streams import validate_seed_ranges

def worlds(base):return {'A':{'0':base,'1':base+1024},'B':{'0':base+2048,'1':base+3072}}
class StreamTests(unittest.TestCase):
    def test_distinct_labels_with_same_fixed_seed_do_not_make_replicates(self):
        with self.assertRaisesRegex(ValueError,'overlap independent'):validate_seed_ranges({'FIXED_LLM':{'1':worlds(10000),'2':worlds(10000)}},[],['A','B'])
    def test_explicit_disjoint_fixed_cohorts_and_registered_searched_crns(self):
        mapping={'FULL':{'3100':worlds(10000)},'ORDINARY_QD':{'3100':worlds(10000)},'FIXED_LLM':{'1':worlds(20000),'2':worlds(30000)},'CLASSICAL':{'0':{'A':{'0':0,'1':0},'B':{'0':0,'1':0}}}}
        group=[[{'method':'FULL','policy_seed':3100},{'method':'ORDINARY_QD','policy_seed':3100}]]
        validate_seed_ranges(mapping,group,['A','B'])
        with self.assertRaisesRegex(ValueError,'overlap independent'):validate_seed_ranges(mapping,[],['A','B'])
    def test_partial_range_overlap_is_not_independent(self):
        with self.assertRaisesRegex(ValueError,'overlap independent'):validate_seed_ranges({'FIXED_LLM':{'1':worlds(10000),'2':worlds(10500)}},[],['A','B'])
    def test_fixed_method_cannot_join_shared_model_group(self):
        with self.assertRaisesRegex(ValueError,'cannot include fixed'):validate_seed_ranges({},[[{'method':'FULL','policy_seed':3100},{'method':'FIXED_LLM','policy_seed':1}]],['A','B'])
    def test_mappo_action_seed_shared_across_trained_cohorts_rejected(self):
        with self.assertRaisesRegex(ValueError,'MAPPO action RNG'):validate_seed_ranges({'MAPPO':{'3100':worlds(10000),'3101':worlds(10000)}},[],['A','B'])
if __name__=='__main__':unittest.main()

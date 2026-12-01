import copy,json,tempfile,unittest
from pathlib import Path
from dataclasses import asdict,replace
from gprme.jobs import JobSpec,JobStore
from gprme.aggregate import reference
from gprme.search import canonical_hash
from gprme.compact_scope import require_job_freeze
ROOT=Path(__file__).resolve().parents[1]

class CompactJobFreezeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'work');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.spec=JobSpec('FULL','COMPACT_TEST','test-81000',0,3100,1600000000,'cpu_reference_v1','measured_wall_clock','a'*64,'BOUND_AT_FREEZE','model','tokenizer','source')
        matrix=self.root/'matrix.json';matrix.write_text(json.dumps({'evidence_class':'unit_test_static_matrix_no_experiments','jobs':[{'job':asdict(self.spec)}]}))
        f={'schema':'gprme.compact_evaluation_freeze.v1','status':'FROZEN','confirmatory':False,'compact_protocol':reference(ROOT/'configs/compact_study_v1.json'),'source_commit':'source','model_revision':'model','tokenizer_revision':'tokenizer','matrix':reference(matrix)}
        f['protocol_hash']=canonical_hash(f);self.freeze=f;self.spec=replace(self.spec,protocol_hash=f['protocol_hash'])
    def test_exact_exploratory_job_claimed_only_once(self):
        store=JobStore(self.root/'jobs');attempt=store.begin(self.spec,protocol=self.freeze)
        self.assertIsInstance(attempt,str)
        with self.assertRaisesRegex(RuntimeError,'unresolved'):store.begin(self.spec,protocol=self.freeze)
    def test_unfrozen_wrong_row_and_confirmatory_claim_rejected(self):
        for field,value in [('block','other'),('suite','COMPACT_UNREGISTERED'),('source_commit','other'),('model_revision','other')]:
            with self.subTest(field=field),self.assertRaises(ValueError):require_job_freeze(self.freeze,replace(self.spec,**{field:value}))
        for field,value in [('status','draft'),('confirmatory',True),('source_commit','other')]:
            f=copy.deepcopy(self.freeze);f[field]=value
            with self.assertRaises(ValueError):require_job_freeze(f,self.spec)
        with self.assertRaises(ValueError):JobStore(self.root/'ordinary').begin(replace(self.spec,suite='TEST'),protocol=self.freeze)
    def test_matrix_edit_and_namespace_swap_rejected(self):
        f=copy.deepcopy(self.freeze);f['schema']='gprme.compact_validation_freeze.v1';f['protocol_hash']=canonical_hash({k:v for k,v in f.items() if k!='protocol_hash'})
        with self.assertRaisesRegex(ValueError,'exchanged'):require_job_freeze(f,replace(self.spec,protocol_hash=f['protocol_hash']))
        Path(self.freeze['matrix']['path']).write_text('{}')
        with self.assertRaisesRegex(ValueError,'checksum'):require_job_freeze(self.freeze,self.spec)

"""Lossless storage fixtures only; no model, GPU or timing-fidelity evidence."""
import copy,importlib.util,json,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.compressed_evidence import CompressedDurableRecords
from gprme.evidence import DurableRecords
from gprme.record_io import layout,stream_path,read_records
from gprme.evaluation import PanelEvaluator
from gprme.schema import DEFAULT_GENOME,plan
from gprme.serving import FixtureBackend
from gprme.telemetry import GPUTelemetry
from gprme.mutation_policy import TrainingFeedbackStore,file_digest
from test_mutation_policy import fixture_panel,write
PROJECT=Path(__file__).resolve().parents[1]
class PanelCompressionTests(unittest.TestCase):
    def test_declared_reader_roundtrip_and_corrupt_tail_rejected(self):
        spec=importlib.util.spec_from_file_location('_independent_compression_reader',PROJECT/'analysis/audit_panel_integration.py');auditor=importlib.util.module_from_spec(spec);spec.loader.exec_module(auditor)
        records=[{'x':[1,2],'unicode':'λ'},{'x':'record2'}]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);write(root/'record_manifest.json',layout('gzip_members_v1'));path=stream_path(root,'events')
            sink=CompressedDurableRecords(path,records);sink.close()
            self.assertEqual(read_records(root/'events.jsonl'),records);self.assertEqual(auditor.rows(root/'events.jsonl'),records)
            original=path.read_bytes();path.write_bytes(original[:-1])
            with self.assertRaises(ValueError):read_records(root/'events.jsonl')
            with self.assertRaises((EOFError,OSError)):auditor.rows(root/'events.jsonl')
    def test_feedback_reads_explicit_gzip_paths_and_requires_layout_seal(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate,job=fixture_panel(Path(folder));old=[]
            for role in ('healthy','partition','fault','mixed'):
                directory=candidate/role;write(directory/'record_manifest.json',layout('gzip_members_v1'))
                for name in ('events','network_events'):
                    path=directory/(name+'.jsonl');records=[json.loads(line) for line in path.read_text().splitlines()];old.append((path,path.read_bytes()))
                    sink=CompressedDurableRecords(stream_path(directory,name),records);sink.close()
            ev=json.loads((candidate/'evaluation.json').read_text());ev['artifacts']={str(p.relative_to(candidate)):{'sha256':file_digest(p),'bytes':p.stat().st_size} for p in candidate.rglob('*') if p.is_file() and p.name!='evaluation.json'}
            write(candidate/'evaluation.json',ev);result=json.loads((job/'result.json').read_text());result['metrics']=ev;write(job/'result.json',result);write(job/'complete.json',{'job_key':job.name,'result_sha256':file_digest(job/'result.json')})
            store=TrainingFeedbackStore('private_plan_v4');store.register(candidate,job);self.assertEqual(store.for_parent(DEFAULT_GENOME)['records'][0]['valid_tasks'],1)
            self.assertTrue(all(path.read_bytes()==original for path,original in old))
            (candidate/'healthy/record_manifest.json').write_text('{}')
            with self.assertRaises((ValueError,KeyError)):TrainingFeedbackStore('private_plan_v4').register(candidate,job)
    def test_compressed_telemetry_uses_same_samples_and_terminal_close(self):
        ready=threading.Event();calls=[]
        class Reader:
            def __init__(self,uuid):self.uuid=uuid
            def read(self):
                calls.append(1)
                if len(calls)>=2:ready.set()
                return {'origin':'synthetic_test_fixture','gpu_uuid':self.uuid,'gpu_name':'SYNTHETIC','power_mw':1000,'total_energy_mj':len(calls)*10,'memory_used_bytes':10,'memory_total_bytes':100}
            def close(self):pass
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'telemetry.jsonl.gz'
            with GPUTelemetry('GPU-fixture',path,interval=.001,reader_factory=Reader,record_factory=CompressedDurableRecords) as meter:self.assertTrue(ready.wait(1))
            self.assertEqual(read_records(path),list(meter.samples));self.assertGreaterEqual(meter.summary()['samples'],3)
    def test_ordinary_attachment_retains_initialize_startup_and_network_prefix(self):
        from gprme.engine import Engine
        from gprme.world import development_world
        for format_name in ('jsonl','gzip_members_v1'):
            with self.subTest(format=format_name),tempfile.TemporaryDirectory() as folder:
                directory=Path(folder);cfg=json.loads((PROJECT/'configs/integration_development.json').read_text());cfg['record_format']=format_name
                e=PanelEvaluator(directory/'panel',cfg,None,method='FULL',policy_seed=1,source_commit='prefix-fixture')
                raw=FixtureBackend(lambda c:plan(c['time'],('wait',[]),ttl=2));engine=Engine(development_world(100,8,'healthy'),raw)
                engine.step();engine.step()
                engine.network.send('h0','h1',{'kind':'synthetic_prefix_fixture'},engine.now,engine.now+10)
                prefix={name:copy.deepcopy(getattr(engine,name)) for name in ('events','requests_log','trajectory')};prefix['network_events']=copy.deepcopy(engine.network.events)
                self.assertEqual(prefix['events'][0]['kind'],'initialize');self.assertTrue(any(row['kind']=='request_submitted' and 'startup' in row['triggers'] for row in prefix['events']))
                self.assertTrue(prefix['network_events'])
                write(directory/'record_manifest.json',layout(format_name));sinks=e._record_engine(engine,directory)
                engine.close()
                for sink in sinks:sink.close()
                for name,records in prefix.items():self.assertEqual(read_records(directory/(name+'.jsonl'))[:len(records)],records)

    def test_real_four_worlds_four_forks_retain_exact_snapshot_prefixes_compressed(self):
        cfg=json.loads((PROJECT/'configs/integration_development.json').read_text());cfg['record_format']='gzip_members_v1'
        def factory(*args):return FixtureBackend(lambda c:plan(c['time'],('wait',[]),ttl=2))
        with tempfile.TemporaryDirectory(dir=PROJECT/'work') as folder,patch('gprme.evidence.os.fsync'):
            evaluator=PanelEvaluator(folder,cfg,factory,method='FULL',policy_seed=1,source_commit='compression-fixture');result=evaluator(DEFAULT_GENOME,cfg['panel']);candidate=Path(evaluator.calls[0]['directory'])
            self.assertEqual((len(result.episodes),len(result.probes)),(4,4));self.assertEqual(result.descriptors(cfg['panel'])['quality'],0)
            for role in ('healthy','partition','fault','mixed'):
                events=read_records(candidate/role/'events.jsonl');self.assertEqual(events[0]['kind'],'initialize')
                self.assertTrue(any(row['kind']=='request_submitted' and 'startup' in row['triggers'] for row in events))
            from gprme.snapshot import EngineSnapshot,decode
            for role in ('partition','mixed'):
                doc=EngineSnapshot((candidate/role/'snapshot.json').read_bytes()).validate();state=decode(doc['state'])
                for cut in (0,1):
                    directory=candidate/role/f'probe-{cut}'
                    for name in ('events','requests_log','trajectory','network_events'):
                        expected=state['network']['events'] if name=='network_events' else state['engine'][name]
                        actual=read_records(directory/(name+'.jsonl'));self.assertEqual(actual[:doc['log_offsets'][name]],expected)
                    self.assertEqual(sum(v['kind']=='probe_intervention' for v in read_records(directory/'events.jsonl')),1)
                    self.assertFalse((directory/'events.jsonl').exists());self.assertTrue((directory/'events.jsonl.gz').exists())
if __name__=='__main__':unittest.main()

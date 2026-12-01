import hashlib,importlib.util,json,os,shutil,signal,subprocess,sys,tempfile,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(path):
 spec=importlib.util.spec_from_file_location('_queue_test_helpers',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

class MAPPOQueueTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'work');self.path=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def bundle(self,delay):
  bundle=self.path/'captured';bundle.mkdir();(bundle/'source/gprme').mkdir(parents=True);(bundle/'source/gprme/__init__.py').write_text('')
  shutil.copyfile(ROOT/'scripts/train_mappo.py',bundle/'helpers.py');shutil.copyfile(ROOT/'scripts/launch_mappo_full.py',bundle/'launch_mappo_full.py')
  fixture='''import importlib.util,json,os,signal,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('helpers',ROOT/'helpers.py');helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
verify_bundle=helpers.verify_bundle
reserve_available=helpers.reserve_available
if __name__=='__main__':
 meta=verify_bundle(ROOT);assert helpers.sha(__file__)==meta['runner_sha256'];assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
 args=sys.argv;seed=int(args[args.index('--seed')+1]);cfg=json.loads((ROOT/'config.json').read_text());stopped=[False]
 signal.signal(signal.SIGUSR1,lambda a,b:stopped.__setitem__(0,True))
 print(json.dumps({'event':'fixture_ready','pid':os.getpid(),'seed':seed}),flush=True)
 began=time.monotonic()
 while time.monotonic()-began<(cfg.get('first_seed_delay',cfg['fixture_delay']) if seed==3100 else cfg['fixture_delay']) and not stopped[0]:time.sleep(.01)
 report=ROOT/f'fixture-result-{seed}.json';report.write_text(json.dumps({'source_digest':meta['source_digest'],'seed':seed,'joint_transitions':cfg['actual_full_joint_transitions_per_seed'],'fixture_only':True,'owned_stop_observed':stopped[0]}))
 print(json.dumps({'event':'finished','manifest':str(report),'status':'paused_at_verified_episode_boundary' if stopped[0] else 'completed_training_run'}),flush=True)
'''
  (bundle/'train_mappo.py').write_text(fixture);cfg={'full_training_authorized_by_config':True,'max_concurrent_workers':3,'minimum_free_bytes':0,'training_seeds':[3100,3101,3102,3103,3104],'actual_full_joint_transitions_per_seed':12,'fixture_delay':delay}
  (bundle/'config.json').write_text(json.dumps(cfg));(bundle/'genome.json').write_text('{}');helper=load(ROOT/'scripts/train_mappo.py');sources={'__init__.py':sha(bundle/'source/gprme/__init__.py')};aux={'helpers.py':sha(bundle/'helpers.py')}
  meta={'source_sha256':sources,'runner_sha256':sha(bundle/'train_mappo.py'),'launcher_sha256':sha(bundle/'launch_mappo_full.py'),'config_sha256':sha(bundle/'config.json'),'genome_sha256':sha(bundle/'genome.json'),'auxiliary_sha256':aux}
  meta['source_digest']=helper.source_digest(sources,meta['runner_sha256'],meta['config_sha256'],meta['genome_sha256'],aux);(bundle/'bundle.json').write_text(json.dumps(meta));return bundle
 def command(self,bundle):return [sys.executable,str(bundle/'launch_mappo_full.py'),'--launch','--bundle',str(bundle),'--bundle-sha256',sha(bundle/'bundle.json')]
 def test_captured_launcher_runs_exact_fixture_with_three_worker_limit(self):
  bundle=self.bundle(.15);run=subprocess.run(self.command(bundle),cwd=ROOT,capture_output=True,text=True,timeout=15);self.assertEqual(run.returncode,0,run.stderr)
  state=json.loads((bundle/'queue/queue.json').read_text());self.assertEqual(state['status'],'complete');self.assertEqual(len(state['jobs']),5);self.assertEqual(len({r['pid'] for r in state['jobs']}),5)
  events=sorted([(r['started_monotonic'],1) for r in state['jobs']]+[(r['finished_monotonic'],-1) for r in state['jobs']]);live=peak=0
  for _,delta in events:live+=delta;peak=max(peak,live)
  self.assertLessEqual(peak,3);self.assertGreaterEqual(peak,2)
 def test_sigusr1_settles_only_owned_children_without_launching_queued_seeds(self):
  bundle=self.bundle(10);process=subprocess.Popen(self.command(bundle),cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   limit=time.monotonic()+8
   while time.monotonic()<limit:
    path=bundle/'queue/queue.json'
    if path.exists():
     state=json.loads(path.read_text())
     if len(state['jobs'])==3 and all('fixture_ready' in (ROOT/r['log']).read_text() for r in state['jobs']):break
    time.sleep(.02)
   else:self.fail('fixture children did not start')
   process.send_signal(signal.SIGUSR1);out,error=process.communicate(timeout=10);self.assertEqual(process.returncode,0,error)
   state=json.loads(path.read_text());self.assertEqual(state['status'],'stopped_requires_review');self.assertEqual(len(state['jobs']),3);self.assertEqual(len(state['unstarted_seeds']),2)
   self.assertTrue(all(r['exit_code']==0 and r.get('stop_requested') for r in state['jobs']))
   for row in state['jobs']:self.assertTrue(json.loads(Path(row['terminal_event']['manifest']).read_text())['owned_stop_observed'])
  finally:
   if process.poll() is None:process.send_signal(signal.SIGUSR1);process.communicate(timeout=12)
 def test_orchestrator_error_waits_for_owned_children_to_settle(self):
  bundle=self.bundle(10);cfg=json.loads((bundle/'config.json').read_text());cfg['first_seed_delay']=.4;(bundle/'config.json').write_text(json.dumps(cfg));helper=load(ROOT/'scripts/train_mappo.py');meta=json.loads((bundle/'bundle.json').read_text());meta['config_sha256']=sha(bundle/'config.json');meta['source_digest']=helper.source_digest(meta['source_sha256'],meta['runner_sha256'],meta['config_sha256'],meta['genome_sha256'],meta['auxiliary_sha256']);(bundle/'bundle.json').write_text(json.dumps(meta))
  process=subprocess.Popen(self.command(bundle),cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   limit=time.monotonic()+8
   while time.monotonic()<limit:
    path=bundle/'queue/queue.json'
    if path.exists():
     state=json.loads(path.read_text())
     if len(state['jobs'])==3 and all('fixture_ready' in (ROOT/r['log']).read_text() for r in state['jobs']):break
    time.sleep(.01)
   else:self.fail('fixture children did not start')
   meta['tampered_after_start']=True;(bundle/'bundle.json').write_text(json.dumps(meta));out,error=process.communicate(timeout=10);self.assertNotEqual(process.returncode,0)
   state=json.loads(path.read_text());self.assertEqual(state['status'],'orchestrator_error_owned_children_settled');self.assertEqual(state['running_owned_pids'],[]);self.assertTrue(all('exit_code' in row for row in state['jobs']));self.assertEqual(len(state['unstarted_seeds']),2)
  finally:
   if process.poll() is None:process.send_signal(signal.SIGUSR1);process.communicate(timeout=12)
 def test_setup_failure_is_journaled_before_manifest_exists(self):
  folder=ROOT/'work/mappo_setup_attempts';before=set(folder.glob('*.jsonl')) if folder.exists() else set()
  run=subprocess.run([sys.executable,str(ROOT/'scripts/train_mappo.py'),'--execute','--pilot','--config',str(self.path/'absent.json')],cwd=ROOT,capture_output=True,text=True,timeout=5);self.assertNotEqual(run.returncode,0)
  new=set(folder.glob('*.jsonl'))-before;self.assertEqual(len(new),1);rows=[json.loads(line) for line in next(iter(new)).read_text().splitlines()]
  self.assertEqual(rows[0]['event'],'attempt_started');self.assertEqual(rows[-1]['event'],'attempt_failed');self.assertGreaterEqual(rows[-1]['cpu_seconds'],0)
 def test_bundle_tampering_and_shared_reserve_are_rejected(self):
  bundle=self.bundle(.01);helper=load(ROOT/'scripts/train_mappo.py');helper.verify_bundle(bundle);(bundle/'source/gprme/__init__.py').write_text('changed')
  with self.assertRaises(ValueError):helper.verify_bundle(bundle)
  cfg={'minimum_free_bytes':20*2**30,'max_concurrent_workers':3,'per_worker_episode_headroom_bytes':64*2**20,'per_worker_checkpoint_headroom_bytes':64*2**20};threshold=20*2**30+3*128*2**20
  self.assertTrue(helper.reserve_available(cfg,threshold));self.assertFalse(helper.reserve_available(cfg,threshold-1))
if __name__=='__main__':unittest.main()

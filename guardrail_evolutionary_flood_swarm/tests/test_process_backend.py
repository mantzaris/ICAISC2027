"""Actual spawn/IPC correctness; recorded fixtures are not live-model evidence."""
from concurrent.futures import ThreadPoolExecutor
import copy
import importlib.util
import os
import signal
import threading
import time
import unittest
from gprme.engine import Engine
from gprme.schema import Task,canonical,digest
from gprme.world import World,Body
from gprme.serving import Completion
from gprme.snapshot import capture,decode,encode
from gprme.process_backend import ProcessBackend,RecordedBackend,AvailableFuture,ActorProcessFailure


def context(actor,time_value=0.):
    return {'time':time_value,'agent':{'id':actor},'host':{'id':'h'+actor[1:],'position':[5,20]},
            'observations':[],'tasks':[],'assertions':[],'map':{'gateways':{'g0':[5,20]}},
            'neighbors':[],'sent':[]}


def record(c,available=1.):
    completion=Completion(canonical({'expires':60,'requires':[],
        'steps':[{'op':'wait','args':[]}],'fallback':'wait'}))
    return {'context_sha256':digest(c),'available_sim_time':available,'completion':vars(completion)}


def small_world():
    return World(7,[Body('h0',5,20),Body('h1',7,20)],
                 [Task('local',0,5,6,20,sources=2)],horizon=5,loss=0,delay=(.1,.1))


def domain_state(engine):
    state=decode(capture(engine).document()['state'])
    state.pop('backend_state')
    state['ledger']={k:state['ledger'][k] for k in ('credits','host_capacity','data')}
    return digest(encode(state))


class BankBuilder(RecordedBackend):
    def __init__(self):super().__init__({})
    def submit(self,c,rid):
        completion=Completion(canonical({'expires':c['time']+30,'requires':[],
            'steps':[{'op':'sample','args':[]},{'op':'transmit','args':['g0','$sample']}],
            'fallback':'wait'}),7,4)
        self.bank[rid]={'context_sha256':digest(c),'available_sim_time':round(c['time']+.3,8),
                        'completion':vars(completion)}
        return super().submit(c,rid)


class ProcessBackendTests(unittest.TestCase):
    def test_full_engine_recorded_completion_replay_identity_and_service(self):
        builder=BankBuilder();reference=Engine(small_world(),builder)
        reference.advance_until(5)
        expected=domain_state(reference)
        direct=Engine(small_world(),RecordedBackend(builder.bank));direct.advance_until(5)
        workers=ProcessBackend(mode='recorded',bank=builder.bank)
        separate=Engine(small_world(),workers)
        try:
            separate.advance_until(5)
            self.assertEqual(expected,domain_state(direct))
            self.assertEqual(expected,domain_state(separate))
            self.assertEqual(separate.metrics()['valid_tasks'],1)
            self.assertEqual(separate.prompt_tokens,reference.prompt_tokens)
            self.assertEqual(separate.requests,reference.requests)
            self.assertEqual(workers.raw_records,[])
            pids={r['actor']:r['pid'] for r in workers.lifecycle_records if r['event']=='actor_started'}
            self.assertEqual(len(set(pids.values())),2)
            self.assertTrue(all(pid!=os.getpid() for pid in pids.values()))
        finally:
            separate.close();direct.close();reference.close()

    def test_actual_harness_persists_recorded_replay_and_exact_terminal_fingerprint(self):
        import importlib.util,tempfile
        from pathlib import Path
        from gprme.world import development_world
        from gprme.schema import DEFAULT_GENOME
        project=Path(__file__).resolve().parents[1]
        spec=importlib.util.spec_from_file_location('process_fidelity_test_runner',project/'scripts/run_process_fidelity.py')
        runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
        world_spec={'seed':77,'bodies':4,'regime':'healthy','horizon':2.}
        builder=BankBuilder();source=Engine(development_world(**world_spec),builder);source.run();source.close()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            a,_=runner.run_one(root/'direct',RecordedBackend(builder.bank),DEFAULT_GENOME,world_spec,None)
            b,_=runner.run_one(root/'process',ProcessBackend(mode='recorded',bank=builder.bank),DEFAULT_GENOME,world_spec,None)
            self.assertEqual(a['status'],'completed');self.assertEqual(b['status'],'completed')
            self.assertEqual(a['state_sha256'],b['state_sha256'])
            self.assertEqual(a['model_calls']+b['model_calls'],0)
            self.assertTrue((root/'process'/'inference.jsonl').stat().st_size)

    def test_global_two_dispatch_limit_and_only_actor_private_history(self):
        contexts=[context('a'+str(i)) for i in range(4)]
        bank={f'r-{i+1}':record(c) for i,c in enumerate(contexts)}
        service=ProcessBackend(mode='recorded',bank=bank)
        evaluator_secret={'hidden_future_fault':'must never cross process pipe'}
        try:
            with ThreadPoolExecutor(max_workers=4) as pool:
                futures=[pool.submit(lambda c=c,i=i:service.submit(c,f'r-{i+1}').result())
                         for i,c in enumerate(contexts)]
                for future in futures:future.result()
            self.assertLessEqual(service.peak_active,2)
            self.assertEqual(service.peak_active,2)
            replies=[r for r in service.lifecycle_records if r['event']=='ipc_completed']
            self.assertEqual(len(replies),4)
            self.assertTrue(all(r['private_history_count']==1 for r in replies))
            for reply in replies:
                c=next(c for c in contexts if c['agent']['id']==reply['actor'])
                self.assertEqual(reply['private_history_sha256'],digest([c]))
            self.assertNotIn(evaluator_secret['hidden_future_fault'],canonical(service.lifecycle_records))
        finally:service.close()

    def test_idle_crash_requires_explicit_restart_without_reissuing(self):
        c1=context('a0');c2=context('a0',2)
        service=ProcessBackend(mode='recorded',bank={'r-1':record(c1),'r-2':record(c2,3)})
        try:
            service.submit(c1,'r-1').result()
            original_pid=service.workers['a0'][0].pid
            service.stop_actor('a0',reason='registered correctness fault injection')
            with self.assertRaises(ActorProcessFailure):service.submit(c2,'r-2')
            service.restart_actor('a0',reason='explicit test restart after settled idle crash')
            service.submit(c2,'r-2').result()
            self.assertNotEqual(original_pid,service.workers['a0'][0].pid)
            submitted=[r for r in service.lifecycle_records if r['event']=='submitted']
            self.assertEqual([r['request_id'] for r in submitted],['r-1','r-2'])
            replies=[r for r in service.lifecycle_records if r['event']=='ipc_completed']
            self.assertEqual([r['private_history_count'] for r in replies],[1,2])
            self.assertEqual(replies[-1]['private_history_sha256'],digest([c1,c2]))
        finally:service.close()

    def test_inflight_actor_crash_records_failure_and_never_replays_request(self):
        c1=context('a0');c2=context('a0',2)
        service=ProcessBackend(mode='recorded',bank={'r-1':record(c1),'r-2':record(c2,3)},timeout=10)
        try:
            service.submit(c1,'r-1').result()
            process=service.workers['a0'][0]
            os.kill(process.pid,signal.SIGSTOP)  # Owned child; explicit test-only pause.
            with ThreadPoolExecutor(max_workers=1) as caller:
                pending=caller.submit(lambda:service.submit(c2,'r-2').result())
                deadline=time.monotonic()+2
                while not any(r['event']=='ipc_dispatch' and r['request_id']=='r-2' for r in service.lifecycle_records):
                    if time.monotonic()>deadline:self.fail('request never entered IPC')
                    time.sleep(.005)
                service.stop_actor('a0',reason='registered in-flight correctness crash')
                with self.assertRaises(ActorProcessFailure):pending.result(timeout=3)
            self.assertTrue(any(r['event']=='actor_failed' and r['request_id']=='r-2' for r in service.lifecycle_records))
            self.assertEqual(len([r for r in service.lifecycle_records if r['event']=='submitted' and r['request_id']=='r-2']),1)
            self.assertIn('a0',service.failed)
        finally:service.close()

    def test_unknown_server_work_keeps_global_slots_until_explicit_fencing(self):
        from gprme.process_backend import UncertainDispatchCapacity
        c=context('a0');service=ProcessBackend(mode='recorded',bank={'r-1':record(c),'r-2':record(c)})
        service.unknown_work={'old-1':{'fixture':True},'old-2':{'fixture':True}}
        try:
            with self.assertRaises(UncertainDispatchCapacity):service.submit(c,'r-1').result()
            self.assertEqual(service.workers,{})
            self.assertEqual(service.active,0)
            service.resolve_unknown_work('old-1',fencing_evidence={'test_only':'explicit fixture fence'})
            with self.assertRaisesRegex(ValueError,'duplicate request ID'):service.submit(c,'r-1')
            service.submit(c,'r-2').result()
            self.assertEqual(service.peak_active,2)
            self.assertIn('old-2',service.unknown_work)
        finally:service.close()

    @unittest.skipUnless(__import__('importlib').util.find_spec('transformers'), 'optional tokenizer package')
    def test_live_transport_worker_durable_dispatch_ack_without_any_model(self):
        # Protocol fixture: local fake HTTP response and tiny WordLevel tokenizer.
        # No model execution/GPU evidence is produced or claimed by this test.
        import json,tempfile
        from pathlib import Path
        from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
        from tokenizers import Tokenizer,models,pre_tokenizers
        from transformers import PreTrainedTokenizerFast
        from gprme.evidence import DurableRecords
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);tokenizer=Tokenizer(models.WordLevel({'[UNK]':0},unk_token='[UNK]'))
            tokenizer.pre_tokenizer=pre_tokenizers.WhitespaceSplit()
            fast=PreTrainedTokenizerFast(tokenizer_object=tokenizer,unk_token='[UNK]')
            fast.chat_template="{% for m in messages %}{{m['role']}}: {{m['content']}} {% endfor %}assistant:"
            fast.save_pretrained(root/'tokenizer')
            observed=[]
            class Handler(BaseHTTPRequestHandler):
                def do_POST(self):
                    body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    wal=[json.loads(line) for line in (root/'lifecycle.jsonl').read_text().splitlines()]
                    observed.append({'body':body,'intent_already_durable':any(r['event']=='dispatch_intent' for r in wal)})
                    result={'choices':[{'message':{'content':canonical({'expires':60,'requires':[],
                        'steps':[{'op':'wait','args':[]}],'fallback':'wait'})},'finish_reason':'stop'}],
                        'usage':{'prompt_tokens':8,'completion_tokens':4}}
                    data=json.dumps(result).encode();self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
                def log_message(self,*args):pass
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            service=ProcessBackend(mode='live',configuration={'endpoint':f'http://127.0.0.1:{server.server_port}',
                'model':'TRANSPORT_FIXTURE_NO_MODEL','model_revision':'fixture-only',
                'tokenizer_path':str(root/'tokenizer'),'tokenizer_revision':'fixture-only'},timeout=40)
            service.raw_records=DurableRecords(root/'raw.jsonl');service.lifecycle_records=DurableRecords(root/'lifecycle.jsonl')
            try:
                result=service.submit(context('a0'),'r-1').result(timeout=40)
                self.assertEqual(len(observed),1);self.assertTrue(observed[0]['intent_already_durable'])
                self.assertEqual(len(service.raw_records),1)
                self.assertEqual((result.prompt_tokens,result.completion_tokens),(8,4))
                self.assertGreaterEqual(result.completed_monotonic,service.raw_records[0]['end_wall'])
                self.assertTrue(any(r['event']=='worker_completion_clock' for r in service.lifecycle_records))
            finally:
                service.close();service.raw_records.close();service.lifecycle_records.close()
                server.shutdown();server.server_close();thread.join()

    def test_recorded_error_types_and_due_times_survive_ipc(self):
        for category in ('ValueError','TimeoutError','ConnectionError','OSError','AssertionError'):
            c=context('a0');value=record(c,2.3);value['completion']=None
            value['error']={'type':category,'category':category,'message':'synthetic recorded error'}
            direct=RecordedBackend({'r-1':value});process=ProcessBackend(mode='recorded',bank={'r-1':value})
            try:
                a=direct.submit(c,'r-1');b=process.submit(c,'r-1')
                self.assertEqual(a.available_sim_time,b.available_sim_time)
                for future in (a,b):
                    with self.assertRaisesRegex(getattr(__import__('builtins'),category),'synthetic recorded error'):
                        future.result()
                self.assertFalse(process.failed);self.assertFalse(process.unknown_work)
            finally:direct.close();process.close()

    def test_recorded_context_mismatch_is_fatal_not_repaired(self):
        original=context('a0');changed=context('a0',3)
        service=ProcessBackend(mode='recorded',bank={'r-1':record(original)})
        try:
            with self.assertRaisesRegex(ValueError,'context mismatch'):
                service.submit(changed,'r-1').result()
            self.assertFalse(service.history);self.assertFalse(service.workers)
            self.assertFalse(service.request_ids);self.assertFalse(service.outstanding)
        finally:service.close()


if __name__=='__main__':unittest.main()

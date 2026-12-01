"""Real-socket tests against an owned synthetic upstream; never model evidence."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import struct
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request,urlopen
import gprme.gateway as gateway


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup)
        self.root=Path(self.folder.name);self.received=[];self.entered=threading.Event();self.release=threading.Event();self.release.set()
        owner=self
        class Upstream(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                body=self.rfile.read(int(self.headers['Content-Length']));owner.received.append(body);owner.entered.set()
                owner.release.wait(3)
                output=json.dumps({'choices':[{'message':{'content':'{}'},'finish_reason':'stop'}],
                                   'usage':{'prompt_tokens':11,'completion_tokens':7}}).encode()
                self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(output)));self.end_headers();self.wfile.write(output)
        self.upstream=ThreadingHTTPServer(('127.0.0.1',0),Upstream)
        self.worker=threading.Thread(target=self.upstream.serve_forever);self.worker.start()
        self.addCleanup(self.stop_upstream)
        self.override=patch.object(gateway,'UPSTREAM',self.upstream.server_address);self.override.start();self.addCleanup(self.override.stop)
        self.installation={'status':'local_server_ready','model':'TEST_SYNTHETIC_UPSTREAM','launch':{'pid':os.getpid(),'process_identity':gateway._identity(os.getpid())}}
        path=self.root/'installation.json';path.write_text(json.dumps(self.installation))
        self.verification={'status':'verified_local_process_and_file_provenance','installation':self.installation,
            'installation_path':str(path),'installation_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'scope':'synthetic process/HTTP test fixture only, not model attestation'}
        self.body=b'{"model":"TEST_SYNTHETIC_UPSTREAM", "messages":[{"role":"user","content":"private  spacing"}], "stream":false}'

    def stop_upstream(self):
        self.release.set();self.upstream.shutdown();self.worker.join();self.upstream.server_close()

    def fixture(self,name='gateway'):
        fixture=gateway.GatewayFixture(self.root/name,self.verification,listen_port=0).start()
        self.addCleanup(fixture.close);return fixture

    def send(self,fixture,body=None):
        request=Request(fixture.endpoint+'/v1/chat/completions',data=body or self.body,headers={'Content-Type':'application/json'})
        try:
            with urlopen(request,timeout=5) as response:return response.status,response.read()
        except HTTPError as response:
            try:return response.code,response.read()
            finally:response.close()

    def test_exact_bytes_and_half_open_outage_admission(self):
        for label,now,status in [('before',149.999,200),('start',150.,503),('inside',179.999,503),('end',180.,200)]:
            with self.subTest(label=label),patch.object(gateway,'time',SimpleNamespace(monotonic=lambda:now)):
                fixture=self.fixture(label);fixture.arm_at(100.)
                before=len(self.received);actual,_=self.send(fixture);self.assertEqual(actual,status)
                self.assertEqual(len(self.received)-before,int(status==200))
                if status==200:self.assertEqual(self.received[-1],self.body)
                fixture.close();audit=gateway.audit_gateway(fixture.out)
                self.assertEqual(audit['status'],'audited_complete')
                self.assertEqual(audit['intentionally_injected_503'],int(status==503))
                self.assertEqual(audit['model_completion_envelopes'],int(status==200))

    def test_pre_cut_inflight_work_completes_and_close_drains(self):
        clock={'value':100.}
        with patch.object(gateway,'time',SimpleNamespace(monotonic=lambda:clock['value'])):
            fixture=self.fixture();fixture.arm_at(100.);self.release.clear()
            with ThreadPoolExecutor(2) as pool:
                response=pool.submit(self.send,fixture);self.assertTrue(self.entered.wait(2))
                clock['value']=160.;closing=pool.submit(fixture.close)
                self.assertFalse(closing.done());self.release.set()
                self.assertEqual(response.result(timeout=5)[0],200);closing.result(timeout=5)
            audit=gateway.audit_gateway(fixture.out)
            self.assertEqual(audit['model_completion_envelopes'],1);self.assertEqual(audit['completion_tokens_observed'],7)

    def test_unarmed_or_changed_attestation_never_forwards(self):
        fixture=self.fixture();self.assertEqual(self.send(fixture)[0],409)
        fixture.arm_at(time.monotonic())
        Path(self.verification['installation_path']).write_text('changed fixture')
        self.assertEqual(self.send(fixture)[0],500);fixture.close()
        self.assertEqual(self.received,[])
        self.assertEqual(gateway.audit_gateway(fixture.out)['status'],'requires_inspection')

    def test_backend_join_is_exact_and_ambiguous_duplicates_fail(self):
        fixture=self.fixture();fixture.arm_at(time.monotonic());self.assertEqual(self.send(fixture)[0],200);fixture.close()
        record={'request_id':'fixture-r1','server_request':True,'request_body_sha256':hashlib.sha256(self.body).hexdigest()}
        result=gateway.audit_gateway(fixture.out,[record]);self.assertEqual(result['body_hash_joins'][0]['request_id'],'fixture-r1')
        with self.assertRaises(ValueError):gateway.audit_gateway(fixture.out,[record,dict(record,request_id='fixture-r2')])
        path=fixture.out/'bodies/gateway-1.request.bin';path.write_bytes(b'corrupt')
        with self.assertRaises(ValueError):gateway.audit_gateway(fixture.out)

    def test_upstream_disconnect_retains_unknown_work_and_never_retries(self):
        fixture=self.fixture();fixture.arm_at(time.monotonic())
        sock=socket.socket();sock.bind(('127.0.0.1',0));unused=sock.getsockname();sock.close()
        with patch.object(gateway,'UPSTREAM',unused):self.assertEqual(self.send(fixture)[0],502)
        fixture.close();audit=gateway.audit_gateway(fixture.out)
        self.assertEqual(audit['upstream_forward_intents'],1);self.assertEqual(audit['model_completion_envelopes'],0)
        self.assertEqual(len(audit['upstream_work_or_usage_unknown_attempts']),1);self.assertFalse(audit['automatic_retry_allowed'])

    def test_disconnected_client_cannot_erase_upstream_completion_usage(self):
        fixture=self.fixture();fixture.arm_at(time.monotonic());self.release.clear()
        client=socket.create_connection(fixture.server.server_address)
        client.sendall(b'POST /v1/chat/completions HTTP/1.0\r\nHost: localhost\r\nContent-Length: '+str(len(self.body)).encode()+b'\r\n\r\n'+self.body)
        self.assertTrue(self.entered.wait(2));client.setsockopt(socket.SOL_SOCKET,socket.SO_LINGER,struct.pack('ii',1,0));client.close()
        self.release.set();fixture.close();audit=gateway.audit_gateway(fixture.out)
        self.assertEqual(audit['model_completion_envelopes'],1);self.assertEqual(audit['prompt_tokens_observed'],11)
        self.assertEqual(audit['client_delivery_failures'],1)

    def test_engine_physics_continues_and_only_joined_faults_are_expected(self):
        from gprme.serving import FixtureBackend
        from gprme.world import development_world
        from gprme.schema import plan
        fixture=gateway.GatewayFixture(self.root/'engine_gateway',self.verification,
            listen_port=0,outage_after=0.,outage_seconds=.3).start()
        self.addCleanup(fixture.close)
        records=[]
        def decision(context):
            body=json.dumps({'model':'TEST_SYNTHETIC_UPSTREAM','context':context}).encode()
            records.append({'request_id':'r-'+str(len(records)+1),'server_request':True,
                            'request_body_sha256':hashlib.sha256(body).hexdigest()})
            try:
                with urlopen(Request(fixture.endpoint+'/v1/chat/completions',data=body),timeout=5) as response:
                    response.read()
            except HTTPError as error:
                error.close();raise
            return plan(context['time'],('wait',[]),ttl=2)
        backend=FixtureBackend(decision);backend.raw_records=records
        world=development_world(100,4,'healthy');world.horizon=.5
        engine=gateway.gateway_engine_class()(world,backend,wall_clock=True,gateway_fixture=fixture)
        try:metrics=engine.run()
        finally:engine.close();fixture.close()
        self.assertEqual(metrics['physics_steps'],5)
        self.assertEqual(fixture.episode_start,engine.wall_start)
        self.assertEqual(metrics['status'],'infrastructure_failed')
        audit=gateway.audit_gateway(fixture.out,records)
        self.assertGreater(audit['intentionally_injected_503'],0)
        self.assertTrue(gateway.apply_gateway_accounting(metrics,audit,expected_steps=5))
        self.assertEqual(metrics['engine_status'],'infrastructure_failed')
        self.assertEqual(metrics['status'],'completed_controlled_gateway_fault')
        self.assertEqual(metrics['http_attempts'],len(records))
        self.assertEqual(metrics['model_requests'],0)
        metrics['infrastructure_errors'].append({'request':'unrelated','type':'OSError'})
        self.assertFalse(gateway.apply_gateway_accounting(metrics,audit,expected_steps=5))
        self.assertEqual(metrics['status'],'infrastructure_failed')

if __name__=='__main__':unittest.main()

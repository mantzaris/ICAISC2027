"""Owned loopback HTTP 503 fault fixture; never a simulated GPU crash.

No requests occur on import. The caller first uses verify_installation against
http://127.0.0.1:8000, then constructs/starts this proxy and arms it with the
actual Engine.wall_start. Synthetic HTTP tests do not count as live model evidence.
"""
from __future__ import annotations
import copy
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import threading
import time

UPSTREAM = ('127.0.0.1', 8000)
MAX_BYTES = 1024 * 1024


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _json(value):
    return json.dumps(value, separators=(',', ':'), sort_keys=True, allow_nan=False).encode()


def _save(path, data):
    with path.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _identity(pid):
    root = Path('/proc') / str(pid)
    return {'cmdline': root.joinpath('cmdline').read_bytes().decode().split('\0')[:-1],
            'start_ticks': root.joinpath('stat').read_text().rsplit(')', 1)[1].split()[19]}


class GatewayFixture:
    """Failure on gateway admission in [episode_start+50, episode_start+80).

    Requests admitted before the interval continue normally across it. There is
    no response delay, retry, payload rewrite, server kill or OS fault injection.
    ThreadingHTTPServer has daemon_threads=False and blocks on close, so the
    evidence writer stays open until all accepted handlers finish.
    """
    def __init__(self, out, verification, *, listen_port=8001,
                 outage_after=50., outage_seconds=30., upstream_timeout=180.):
        if type(listen_port) is not int or (listen_port!=0 and not 1024 <= listen_port <= 65535) or listen_port == 8000:
            raise ValueError('use a distinct unprivileged loopback port')
        if (not all(math.isfinite(v) for v in (outage_after, outage_seconds, upstream_timeout))
                or outage_after < 0 or outage_seconds <= 0 or upstream_timeout <= 0):
            raise ValueError('finite positive outage duration/timeout required')
        self.verification = copy.deepcopy(verification)
        if verification.get('status') != 'verified_local_process_and_file_provenance':
            raise ValueError('existing verify_installation result required')
        self.installation = self.verification['installation']
        if self.installation.get('status') != 'local_server_ready':
            raise ValueError('upstream installation is not ready')
        self._check_upstream()
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=False)
        (self.out / 'bodies').mkdir()
        self.lock = threading.RLock()
        self.stream = (self.out / 'gateway.events.jsonl').open('x')
        self.sequence = self.attempt_sequence = 0
        self.previous_hash = '0' * 64
        self.episode_start = None
        self.after, self.duration, self.timeout = outage_after, outage_seconds, upstream_timeout
        self.closed = self.started = False
        source = Path(__file__).read_bytes()
        _save(self.out / 'gateway_source.py', source)
        _save(self.out / 'upstream_verification.json', _json(self.verification))
        self.manifest = {
            'schema': 1, 'fixture': 'LOCAL_HTTP_GATEWAY_503', 'development_only': True,
            'upstream': f'http://{UPSTREAM[0]}:{UPSTREAM[1]}',
            'endpoint': f'http://127.0.0.1:{listen_port}',
            'upstream_installation_sha256': verification['installation_sha256'],
            'source_sha256': _sha(source), 'after_seconds': outage_after,
            'duration_seconds': outage_seconds,
            'clock': 'time.monotonic shared with same-host Engine.wall_start',
            'admission': 'full request body received, validated and durably recorded',
            'inflight_rule': 'pre-outage admitted requests are forwarded and allowed to complete',
            'payload_rule': 'exact incoming request bytes; no policy/context changes',
            'injection': 'HTTP 503 before upstream connection; not a GPU/server/OS crash',
            'retries': 0, 'timeout_seconds': upstream_timeout,
            'process': {'pid': os.getpid(), 'identity': _identity(os.getpid())}}
        owner = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.0'
            def log_message(self, *_):
                pass
            def do_GET(self):
                if self.path != '/fixture/status':
                    self.send_error(404)
                    return
                body = _json({'armed': owner.episode_start is not None,
                              'episode_start': owner.episode_start,
                              'monotonic': time.monotonic()})
                owner._respond(self, 200, body)
            def do_POST(self):
                self.connection.settimeout(owner.timeout)
                owner._handle(self)
        try:
            self.server = ThreadingHTTPServer(('127.0.0.1', listen_port), Handler)
        except BaseException:
            self.stream.close()
            raise
        self.manifest['endpoint']=f'http://127.0.0.1:{self.server.server_address[1]}'
        _save(self.out / 'gateway_manifest.json', _json(self.manifest))
        self.thread = threading.Thread(target=self.server.serve_forever, name='local-503-gateway')
        self._record('fixture_created', **self.manifest)

    @property
    def endpoint(self):
        return self.manifest['endpoint']

    def _check_upstream(self):
        path = Path(self.verification['installation_path'])
        if _sha(path.read_bytes()) != self.verification['installation_sha256']:
            raise ValueError('upstream installation file changed')
        launch = self.installation['launch']
        if _identity(launch['pid']) != launch['process_identity']:
            raise ValueError('upstream process identity changed')

    def _record(self, event, **fields):
        with self.lock:
            payload = {'sequence': self.sequence, 'previous_sha256': self.previous_hash,
                       'monotonic': time.monotonic(), 'event': event, **fields}
            digest = _sha(_json(payload))
            self.stream.write(_json({'payload': payload, 'sha256': digest}).decode() + '\n')
            self.stream.flush()
            os.fsync(self.stream.fileno())
            self.sequence += 1
            self.previous_hash = digest

    def start(self):
        if self.started or self.closed:
            raise RuntimeError('fixture cannot be restarted')
        self.thread.start()
        self.started = True
        self._record('listening')
        return self

    def arm_at(self, episode_start):
        with self.lock:
            if (self.episode_start is not None or not self.started or self.closed
                    or not math.isfinite(episode_start) or episode_start > time.monotonic()):
                raise ValueError('arm exactly once with actual episode wall-start')
            self._record('armed', episode_start=episode_start,
                         outage_start=episode_start+self.after,
                         outage_end=episode_start+self.after+self.duration)
            self.episode_start = episode_start

    def _respond(self, handler, status, body, *, content_type='application/json', attempt=None):
        handler.send_response(status)
        handler.send_header('Content-Type', content_type)
        handler.send_header('Content-Length', str(len(body)))
        handler.send_header('Connection', 'close')
        if attempt is not None:
            handler.send_header('X-GPRME-Gateway-Attempt', attempt)
        handler.end_headers()
        handler.wfile.write(body)

    def _handle(self, handler):
        with self.lock:
            self.attempt_sequence += 1
            attempt = f'gateway-{self.attempt_sequence}'
        received = time.monotonic()
        self._record('http_attempt', attempt=attempt, path=handler.path, received=received)
        response_status, body = 500, _json({'error': 'gateway_fixture_execution_failure'})
        content_type = 'application/json'
        forward_started=False
        try:
            lengths = handler.headers.get_all('Content-Length', [])
            if (handler.path != '/v1/chat/completions' or len(lengths) != 1
                    or not lengths[0].isdigit() or not 0 < int(lengths[0]) <= MAX_BYTES
                    or handler.headers.get('Transfer-Encoding')
                    or handler.headers.get('Content-Encoding')):
                raise ValueError('unsupported path/body framing')
            request_body = handler.rfile.read(int(lengths[0]))
            if len(request_body) != int(lengths[0]):
                raise ValueError('incomplete request body')
            request = json.loads(request_body)
            if (not isinstance(request, dict) or request.get('stream', False) is not False
                    or request.get('model') != self.installation['model']):
                raise ValueError('nonstreaming attested model required')
            body_path = self.out / 'bodies' / (attempt + '.request.bin')
            _save(body_path, request_body)
            self._record('request_retained', attempt=attempt, body_sha256=_sha(request_body),
                         bytes=len(request_body), path=str(body_path.relative_to(self.out)))
            with self.lock:
                admitted = time.monotonic()
                elapsed = None if self.episode_start is None else admitted-self.episode_start
                injected = elapsed is not None and self.after <= elapsed < self.after+self.duration
                self._record('admitted', attempt=attempt, admitted=admitted,
                             episode_seconds=elapsed, inject_503=injected)
            if elapsed is None:
                response_status, body = 409, _json({'error': 'fixture_not_armed'})
                self._record('unarmed_rejection', attempt=attempt, forwarded=False)
            elif injected:
                response_status, body = 503, _json({'error': {'type': 'controlled_gateway_outage',
                    'message': 'Registered local gateway HTTP 503 interval', 'attempt': attempt}})
                self._record('injected_503', attempt=attempt, forwarded=False, gpu_crash=False)
            else:
                self._check_upstream()
                # This is an intent/attempt, not proof of model acceptance.
                self._record('forward_intent', attempt=attempt, body_sha256=_sha(request_body))
                forward_started=True
                connection = http.client.HTTPConnection(*UPSTREAM, timeout=self.timeout)
                try:
                    connection.request('POST', '/v1/chat/completions', body=request_body,
                                       headers={'Content-Type': 'application/json'})
                    response = connection.getresponse()
                    response_status = response.status
                    content_type = response.getheader('Content-Type', 'application/octet-stream')
                    body = response.read(MAX_BYTES+1)
                    if len(body) > MAX_BYTES:
                        raise ValueError('upstream response exceeded fixture byte cap')
                finally:
                    connection.close()
                path = self.out / 'bodies' / (attempt + '.response.bin')
                _save(path, body)
                envelope, usage = False, None
                try:
                    parsed = json.loads(body)
                    usage = parsed['usage']
                    envelope = (response_status == 200 and bool(parsed['choices'])
                                and isinstance(parsed['choices'][0]['message']['content'], str)
                                and all(type(usage[k]) is int and usage[k] >= 0
                                        for k in ('prompt_tokens', 'completion_tokens')))
                except (ValueError, KeyError, IndexError, TypeError):
                    usage = None
                self._record('upstream_response', attempt=attempt, status=response_status,
                             body_sha256=_sha(body), path=str(path.relative_to(self.out)),
                             model_completion_envelope=envelope, usage=usage if envelope else None)
        except (ValueError, KeyError, TypeError) as error:
            self._record('fixture_validation_or_execution_failure', attempt=attempt,
                         error_type=type(error).__name__, message=str(error))
            response_status, body = 500, _json({'error': 'gateway_fixture_validation_failure'})
        except (OSError, http.client.HTTPException) as error:
            # A send may have reached upstream: do not infer zero model work.
            self._record('transport_failure', attempt=attempt, error_type=type(error).__name__,
                         message=str(error), upstream_work_may_be_unobserved=forward_started)
            response_status, body = 502, _json({'error': 'uncontrolled_gateway_transport_failure'})
        except Exception as error:
            self._record('fixture_execution_failure', attempt=attempt,
                         error_type=type(error).__name__, message=str(error))
            response_status, body = 500, _json({'error': 'gateway_fixture_execution_failure'})
        client_body_path = self.out / 'bodies' / (attempt + '.client_response.bin')
        _save(client_body_path, body)
        try:
            self._respond(handler, response_status, body, content_type=content_type, attempt=attempt)
            self._record('client_response_written', attempt=attempt, status=response_status,
                         body_sha256=_sha(body), bytes=len(body))
        except OSError as error:
            self._record('client_delivery_failure', attempt=attempt, status=response_status,
                         error_type=type(error).__name__, message=str(error))
        finally:
            self._record('terminal', attempt=attempt, status=response_status)

    def close(self):
        if self.closed:
            return
        if self.started:
            self.server.shutdown()
            self.thread.join()
        self.server.server_close()  # Wait for accepted request threads.
        try:
            self._record('fixture_closed', attempts=self.attempt_sequence)
        finally:
            self.stream.close()
            self.closed = True
        files = {str(p.relative_to(self.out)): _sha(p.read_bytes())
                 for p in sorted(self.out.rglob('*')) if p.is_file()}
        _save(self.out / 'gateway_final.json', _json({'status': 'closed',
              'attempts': self.attempt_sequence, 'last_event_sha256': self.previous_hash,
              'artifacts_sha256': files}))



def audit_gateway(directory, backend_records=None):
    """Verify complete local provenance and distinguish attempts from model work."""
    directory=Path(directory)
    final=json.loads((directory/'gateway_final.json').read_text())
    for name,expected in final['artifacts_sha256'].items():
        path=(directory/name).resolve()
        if directory.resolve() not in path.parents or _sha(path.read_bytes())!=expected:
            raise ValueError('gateway artifact checksum mismatch: '+name)
    rows=[];previous='0'*64
    for sequence,line in enumerate((directory/'gateway.events.jsonl').read_text().splitlines()):
        row=json.loads(line);payload=row['payload']
        if (payload['sequence']!=sequence or payload['previous_sha256']!=previous or
                _sha(_json(payload))!=row['sha256']):raise ValueError('gateway journal chain mismatch')
        previous=row['sha256'];rows.append(payload)
    if previous!=final['last_event_sha256']:raise ValueError('gateway terminal chain mismatch')
    def by_event(kind):
        values=[row for row in rows if row['event']==kind]
        result={row['attempt']:row for row in values}
        if len(result)!=len(values):raise ValueError('duplicate gateway event: '+kind)
        return result
    attempts=by_event('http_attempt');terminal=by_event('terminal');retained=by_event('request_retained')
    forwarded=by_event('forward_intent');responses=by_event('upstream_response');injected=by_event('injected_503')
    if set(attempts)!=set(terminal) or len(attempts)!=final['attempts']:
        raise ValueError('gateway requests were not completely drained')
    if not set(responses)<=set(forwarded)<=set(retained)<=set(attempts):raise ValueError('orphan gateway event')
    if set(injected)&set(forwarded) or any(terminal[aid]['status']!=503 for aid in injected):
        raise ValueError('injected outage forwarded a request or changed status')
    for aid,row in retained.items():
        body=(directory/row['path']).read_bytes()
        if _sha(body)!=row['body_sha256']:raise ValueError('gateway input body mismatch')
        if aid in forwarded and forwarded[aid]['body_sha256']!=row['body_sha256']:
            raise ValueError('gateway forwarded altered body')
    completed=[];prompt=output=0
    for aid,row in responses.items():
        body=(directory/row['path']).read_bytes()
        if _sha(body)!=row['body_sha256']:raise ValueError('gateway upstream response mismatch')
        if row['model_completion_envelope']:
            value=json.loads(body);usage=value['usage']
            if row['status']!=200 or usage!=row['usage']:raise ValueError('gateway model usage mismatch')
            if any(type(usage[k]) is not int or usage[k]<0 for k in ('prompt_tokens','completion_tokens')):raise ValueError('invalid gateway token usage')
            completed.append(aid);prompt+=usage['prompt_tokens'];output+=usage['completion_tokens']
    joins=[]
    if backend_records is not None:
        server=[r for r in backend_records if r.get('server_request')]
        hashes=[r.get('request_body_sha256') for r in server]
        gateway_hashes=[r['body_sha256'] for r in retained.values()]
        if (None in hashes or len(hashes)!=len(set(hashes)) or len(gateway_hashes)!=len(set(gateway_hashes))
                or set(hashes)!=set(gateway_hashes)):
            raise ValueError('ambiguous or incomplete backend/gateway body-hash join')
        mapped={row['body_sha256']:aid for aid,row in retained.items()}
        joins=[{'request_id':r['request_id'],'gateway_attempt':mapped[r['request_body_sha256']]} for r in server]
    unknown=sorted(set(forwarded)-set(completed))
    other_failures=[aid for aid,row in terminal.items() if row['status']!=200 and aid not in injected]
    return {'schema':1,'status':'requires_inspection' if unknown or other_failures else 'audited_complete',
        'fixture':'LOCAL_HTTP_GATEWAY_503','gpu_or_server_crash':False,'http_attempts':len(attempts),
        'intentionally_injected_503':len(injected),'upstream_forward_intents':len(forwarded),
        'upstream_http_responses':len(responses),'model_completion_envelopes':len(completed),
        'prompt_tokens_observed':prompt,'completion_tokens_observed':output,
        'upstream_work_or_usage_unknown_attempts':unknown,'other_http_failures':other_failures,
        'client_delivery_failures':len(by_event('client_delivery_failure')),
        'body_hash_joins':joins,
        'injected_request_ids':[r['request_id'] for r in joins if r['gateway_attempt'] in injected],
        'final_manifest_sha256':_sha((directory/'gateway_final.json').read_bytes()),
        'automatic_retry_allowed':False,
        'counts_scope':'HTTP attempts, forward intents and completion envelopes are distinct; unknown upstream work is never assigned zero cost.'}


def gateway_engine_class():
    """Episode-only clock adapter; no policy, context or physics modification."""
    from .engine import Engine
    class GatewayClockEngine(Engine):
        def __init__(self, *args, gateway_fixture, **kwargs):
            self.gateway_fixture=gateway_fixture
            super().__init__(*args, **kwargs)
        def step(self):
            if self.gateway_fixture.episode_start is None:
                self.gateway_fixture.arm_at(self.wall_start)
                self.emit('controlled_gateway_armed', after_seconds=self.gateway_fixture.after,
                          duration_seconds=self.gateway_fixture.duration,
                          episode_wall_start=self.wall_start, gpu_or_server_crash=False)
            return super().step()
    return GatewayClockEngine


def apply_gateway_accounting(metrics, audit, *, expected_steps):
    """Preserve engine transport failures; classify only joined intentional 503s.

    The raw engine request count denotes downstream HTTP attempts. Physical
    upstream dispatch intent and completed model envelopes remain separate.
    """
    engine_status=metrics.get('engine_status',metrics['status'])
    errors=metrics.get('infrastructure_errors',[])
    expected=set(audit['injected_request_ids'])
    observed=[error.get('request') for error in errors]
    controlled=(audit['status']=='audited_complete' and audit['intentionally_injected_503']>0
        and audit['client_delivery_failures']==0 and len(observed)==len(expected)
        and set(observed)==expected and all(error.get('type')=='HTTPError' for error in errors)
        and not metrics.get('execution_errors') and not metrics.get('policy_errors')
        and metrics.get('structural_violations',0)==0 and metrics['physics_steps']==expected_steps
        and metrics['unfinished_requests']==0)
    metrics.update(engine_status=engine_status,http_attempts=audit['http_attempts'],
        model_requests=audit['upstream_forward_intents'],
        model_requests_scope='physical upstream dispatch intents; injected HTTP503 attempts excluded; unknown work explicitly flagged',
        model_completions=audit['model_completion_envelopes'],
        gateway_observed_prompt_tokens=audit['prompt_tokens_observed'],
        gateway_observed_completion_tokens=audit['completion_tokens_observed'],
        controlled_gateway_outcome='completed_as_declared' if controlled else 'requires_inspection',
        automatic_retry_allowed=False)
    metrics['status']=('completed_controlled_gateway_fault' if controlled else
                       'gateway_fault_incomplete' if engine_status=='completed' else engine_status)
    return controlled

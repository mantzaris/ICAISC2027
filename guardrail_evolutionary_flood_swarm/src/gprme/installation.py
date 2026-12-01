"""Local process/file provenance; not remote or hardware-backed attestation."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen


# vLLM0.11 V1 reads this engine-level setting, not the per-request field.
STRUCTURED_OUTPUTS_CONFIG = {'backend': 'xgrammar', 'disable_any_whitespace': True}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        while block := stream.read(8 * 1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def serialized(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + '.tmp')
    with temporary.open('wb') as stream:
        stream.write(serialized(value)); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)
    sync_directory(path.parent)


def process_identity(pid):
    root = Path('/proc') / str(pid)
    return {'cmdline': root.joinpath('cmdline').read_bytes().decode().split('\0')[:-1],
            'start_ticks': root.joinpath('stat').read_text().rsplit(')', 1)[1].split()[19]}


def process_environment(pid):
    return dict(part.split('=', 1) for part in (Path('/proc') / str(pid) / 'environ').read_bytes().decode().split('\0') if '=' in part)


def verify_model_files(manifest_path):
    """Rehash every immutable-snapshot file before starting the model process."""
    manifest_path = Path(manifest_path)
    manifest = json.loads(manifest_path.read_text())
    if manifest.get('status') != 'all_files_verified_against_upstream' or not manifest.get('files'):
        raise ValueError('model manifest lacks upstream-verified files')
    root = Path(manifest['local_path']).resolve()
    seen, total = set(), 0
    for row in manifest['files']:
        relative = Path(row['file'])
        target = (root / relative).resolve()
        if relative.is_absolute() or root not in target.parents or row['file'] in seen:
            raise ValueError('unsafe or duplicate model manifest path')
        seen.add(row['file'])
        if row.get('upstream_verified') is not True or target.stat().st_size != row['bytes'] or sha256(target) != row['sha256']:
            raise ValueError('model bytes differ from verified snapshot: ' + row['file'])
        total += row['bytes']
    if total != manifest['total_bytes']:
        raise ValueError('model manifest total byte count mismatch')
    return {'status': 'all_files_rehashed_before_launch', 'verified_utc': datetime.now(timezone.utc).isoformat(),
            'files': len(seen), 'bytes': total, 'manifest_sha256': sha256(manifest_path)}


def verify_compatibility_patch(manifest_path, script_path):
    """Verify the exact two-file UUID backport and its reproduction source."""
    manifest_path, script_path = Path(manifest_path), Path(script_path)
    payload = manifest_path.read_bytes()
    manifest = json.loads(payload)
    if manifest.get('version') != '0.11.0+gprme.uuid1':
        raise ValueError('unexpected vLLM compatibility patch version')
    if sha256(script_path) != manifest.get('patch_script_sha256'):
        raise ValueError('compatibility patch script checksum mismatch')
    rows = manifest.get('files', [])
    if len(rows) != 2 or {row['relative'] for row in rows} != {'platforms/interface.py', 'v1/engine/utils.py'}:
        raise ValueError('compatibility patch must identify exactly the two reviewed files')
    for row in rows:
        if sha256(row['path']) != row['patched_sha256']:
            raise ValueError('installed compatibility patch source checksum mismatch: ' + row['relative'])
        if sha256(row['backup']) != row['original_sha256']:
            raise ValueError('compatibility patch original backup checksum mismatch')
    historical = manifest.get('historical_patch_script')
    if historical and sha256(historical['path']) != historical['sha256']:
        raise ValueError('historical patch script checksum mismatch')
    return {'status': 'compatibility_patch_sources_verified', 'manifest_path': str(manifest_path.resolve()),
            'manifest_sha256': hashlib.sha256(payload).hexdigest(), 'patch_script_path': str(script_path.resolve()),
            'patch_script_sha256': sha256(script_path), 'manifest': manifest}


def publish_installation(project, installation):
    """Archive immutable status snapshots; retain compact tracked references."""
    project = Path(project)
    archive = project / 'work/local_gpu_setup/installations'
    archive.mkdir(parents=True, exist_ok=True)
    payload = serialized(installation)
    digest = hashlib.sha256(payload).hexdigest()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    snapshot = archive / (stamp + '-' + digest[:16] + '.json')
    with snapshot.open('xb') as stream:
        stream.write(payload); stream.flush(); os.fsync(stream.fileno())
    sync_directory(archive)
    reference = {'path': str(snapshot.resolve()), 'sha256': digest,
                 'status': installation['status'], 'recorded_utc': stamp}
    latest = dict(installation, immutable_snapshot=reference)
    manifests = project / 'data/manifests'
    history_path = manifests / 'local_installation_history.json'
    history = json.loads(history_path.read_text()) if history_path.exists() else {'schema': 1, 'snapshots': []}
    history['snapshots'].append(reference)
    atomic_json(history_path, history)
    atomic_json(manifests / 'local_installation.json', latest)
    return latest


def _option(argv, flag):
    if argv.count(flag) != 1 or argv.index(flag) + 1 >= len(argv):
        raise ValueError('missing or repeated server option: ' + flag)
    return argv[argv.index(flag) + 1]


def verify_installation(path, endpoint, model, model_revision, tokenizer_revision, tokenizer_path):
    """Validate a live local launch and return an auditable value snapshot.

    Model bytes are checked at launch; this routine validates the retained launch
    evidence, current model-manifest/lock bytes, process identity/environment,
    launch arguments and API model identity. It does not attest GPU memory.
    """
    path = Path(path)
    original = path.read_bytes()
    installation = json.loads(original)
    if installation.get('status') != 'local_server_ready':
        raise ValueError('installation does not record a ready local server')
    expected = {'model': model, 'model_revision': model_revision,
                'tokenizer_revision': tokenizer_revision, 'dtype': 'bfloat16',
                'context_tokens': 4096, 'concurrency': 2, 'remote_inference': False,
                'structured_outputs_config': STRUCTURED_OUTPUTS_CONFIG}
    if any(installation.get(key) != value for key, value in expected.items()):
        raise ValueError('installation model/revision/serving configuration mismatch')
    if Path(tokenizer_path).resolve() != Path(installation['model_path']).resolve():
        raise ValueError('tokenizer path differs from pinned local model snapshot')
    ref = installation['immutable_snapshot']
    snapshot_bytes = Path(ref['path']).read_bytes()
    if hashlib.sha256(snapshot_bytes).hexdigest() != ref['sha256']:
        raise ValueError('immutable installation snapshot checksum mismatch')
    base = {key: value for key, value in installation.items() if key != 'immutable_snapshot'}
    if json.loads(snapshot_bytes) != base:
        raise ValueError('latest installation differs from retained snapshot')
    manifest_path = Path(installation['model_manifest_path'])
    if sha256(manifest_path) != installation['model_manifest_sha256']:
        raise ValueError('model manifest changed after launch')
    manifest = json.loads(manifest_path.read_text())
    if any(manifest.get(key) != value for key, value in [('model', model), ('model_revision', model_revision), ('tokenizer_revision', tokenizer_revision)]):
        raise ValueError('model manifest revision mismatch')
    if Path(manifest['local_path']).resolve() != Path(installation['model_path']).resolve():
        raise ValueError('model manifest local path mismatch')
    checked = installation.get('model_file_verification', {})
    if checked.get('status') != 'all_files_rehashed_before_launch' or checked.get('manifest_sha256') != installation['model_manifest_sha256']:
        raise ValueError('no matching model byte verification at launch')
    if sha256(installation['requirements_path']) != installation['requirements_sha256']:
        raise ValueError('environment lock changed after launch')
    patch = installation.get('compatibility_patch')
    if patch is None:
        raise ValueError('missing UUID compatibility patch attestation')
    verified_patch = verify_compatibility_patch(patch['manifest_path'], patch['patch_script_path'])
    if verified_patch != patch:
        raise ValueError('compatibility patch changed after launch')
    launch = installation['launch']
    identity = process_identity(launch['pid'])
    if identity != launch['process_identity'] or identity['cmdline'] != launch['argv']:
        raise ValueError('server process identity changed or launch argv mismatch')
    environment = process_environment(launch['pid'])
    if environment.get('CUDA_VISIBLE_DEVICES') != installation['gpu_uuid'] or launch['gpu_uuid'] != installation['gpu_uuid']:
        raise ValueError('server GPU UUID exposure differs from attested device')
    if installation.get('gpu_name') != 'NVIDIA RTX 5000 Ada Generation' or not installation['gpu_uuid'].startswith('GPU-'):
        raise ValueError('unapproved GPU identity')
    argv = identity['cmdline']
    expected_options = {'--model': installation['model_path'], '--tokenizer': installation['model_path'],
                        '--served-model-name': model, '--dtype': 'bfloat16', '--max-model-len': '4096',
                        '--max-num-seqs': '2', '--gpu-memory-utilization': '0.70',
                        '--host': '127.0.0.1', '--port': '8000'}
    if any(_option(argv, key) != value for key, value in expected_options.items()):
        raise ValueError('live server options differ from pinned launch')
    try:
        structured=json.loads(_option(argv,'--structured-outputs-config'))
    except (ValueError,TypeError) as error:
        raise ValueError('live structured-output configuration missing or invalid') from error
    if structured != STRUCTURED_OUTPUTS_CONFIG:
        raise ValueError('live structured-output whitespace/backend configuration mismatch')
    parsed = urlparse(endpoint)
    if parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost') or parsed.port != 8000 or parsed.path not in ('', '/') or parsed.query or parsed.fragment or parsed.username or parsed.password:
        raise ValueError('endpoint must address the attested loopback server')
    with urlopen(endpoint.rstrip('/') + '/v1/models', timeout=5) as response:
        models = json.load(response)
    matches = [entry for entry in models['data'] if entry.get('id') == model]
    if len(matches) != 1 or matches[0].get('root') != installation['model_path'] or matches[0].get('max_model_len') != 4096:
        raise ValueError('live model API root/context mismatch')
    # Detect PID replacement during the API read as well as before it.
    if process_identity(launch['pid']) != identity:
        raise ValueError('server process changed during verification')
    return {'status': 'verified_local_process_and_file_provenance', 'verified_utc': datetime.now(timezone.utc).isoformat(),
            'installation_path': str(path.resolve()), 'installation_sha256': hashlib.sha256(original).hexdigest(),
            'installation': installation, 'server_models': models,
            'scope': 'Local launch process/file provenance; model bytes rehashed before launch; not remote cryptographic or GPU-memory attestation.'}

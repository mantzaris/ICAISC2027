import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from gprme.installation import (publish_installation, sha256, verify_installation,
                                verify_model_files, verify_compatibility_patch, STRUCTURED_OUTPUTS_CONFIG)


class InstallationTests(unittest.TestCase):
    def fixture(self, root):
        model_dir = root / 'models/pinned'
        model_dir.mkdir(parents=True)
        (model_dir / 'config.json').write_text('{"model":"fixture"}')
        (model_dir / 'model.safetensors').write_bytes(b'fixture-weight-bytes')
        manifests = root / 'data/manifests'; manifests.mkdir(parents=True)
        (root / 'configs').mkdir()
        lock = root / 'configs/local_gpu_requirements.lock'; lock.write_text('test==1\n')
        manifest_path = manifests / 'local_model.json'
        model = {'model': 'Qwen/Qwen3-8B', 'model_revision': 'abc', 'tokenizer_revision': 'abc',
                 'local_path': str(model_dir), 'status': 'all_files_verified_against_upstream',
                 'files': [{'file': p.name, 'bytes': p.stat().st_size, 'sha256': sha256(p),
                            'upstream_verified': True} for p in sorted(model_dir.iterdir())]}
        model['total_bytes'] = sum(row['bytes'] for row in model['files'])
        manifest_path.write_text(json.dumps(model))
        argv = ['python', '-m', 'vllm.entrypoints.openai.api_server', '--model', str(model_dir),
                '--tokenizer', str(model_dir), '--served-model-name', model['model'], '--dtype', 'bfloat16',
                '--max-model-len', '4096', '--max-num-seqs', '2', '--gpu-memory-utilization', '0.70',
                '--host', '127.0.0.1', '--port', '8000',
                '--structured-outputs-config',json.dumps(STRUCTURED_OUTPUTS_CONFIG)]
        identity = {'cmdline': argv, 'start_ticks': '123'}
        installation = {'status': 'local_server_ready', 'model': model['model'], 'model_revision': 'abc',
                        'tokenizer_revision': 'abc', 'dtype': 'bfloat16', 'context_tokens': 4096,
                        'concurrency': 2, 'remote_inference': False, 'model_path': str(model_dir),
                        'structured_outputs_config':copy.deepcopy(STRUCTURED_OUTPUTS_CONFIG),
                        'model_manifest_path': str(manifest_path), 'model_manifest_sha256': sha256(manifest_path),
                        'model_file_verification': verify_model_files(manifest_path),
                        'requirements_path': str(lock), 'requirements_sha256': sha256(lock),
                        'gpu_uuid': 'GPU-test', 'gpu_name': 'NVIDIA RTX 5000 Ada Generation',
                        'launch': {'pid': 123, 'process_identity': identity, 'argv': argv, 'gpu_uuid': 'GPU-test'}}
        patch_root = root / 'patch'; patch_root.mkdir()
        patch_script = patch_root / 'patch.py'; patch_script.write_text('# frozen reproduction fixture\n')
        patch_files = []
        for index, relative in enumerate(['platforms/interface.py', 'v1/engine/utils.py']):
            original = patch_root / ('original-' + str(index)); original.write_text('original')
            changed = patch_root / ('patched-' + str(index)); changed.write_text('patched')
            patch_files.append({'relative': relative, 'path': str(changed), 'backup': str(original),
                                'original_sha256': sha256(original), 'patched_sha256': sha256(changed)})
        patch_path = manifests / 'vllm_uuid_patch.json'
        patch_path.write_text(json.dumps({'version': '0.11.0+gprme.uuid1', 'patch_script_sha256': sha256(patch_script), 'files': patch_files}))
        installation['compatibility_patch'] = verify_compatibility_patch(patch_path, patch_script)
        publish_installation(root, installation)
        return manifests / 'local_installation.json', installation, identity

    def verify(self, path, install, identity, *, environment=None, api=None, revision='abc'):
        api = api or {'data': [{'id': install['model'], 'root': install['model_path'], 'max_model_len': 4096}]}
        with patch('gprme.installation.process_identity', return_value=identity), \
             patch('gprme.installation.process_environment', return_value=environment or {'CUDA_VISIBLE_DEVICES': 'GPU-test'}), \
             patch('gprme.installation.urlopen', return_value=io.BytesIO(json.dumps(api).encode())):
            return verify_installation(path, 'http://127.0.0.1:8000', install['model'], revision, 'abc', install['model_path'])

    def test_live_local_provenance_accepts_matching_process_and_api(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, install, identity = self.fixture(Path(tmp))
            result = self.verify(path, install, identity)
            self.assertEqual(result['status'], 'verified_local_process_and_file_provenance')
            self.assertEqual(result['installation_sha256'], sha256(path))

    def test_model_rehash_rejects_changed_weight_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, install, _ = self.fixture(Path(tmp))
            (Path(install['model_path']) / 'model.safetensors').write_bytes(b'corrupted')
            with self.assertRaisesRegex(ValueError, 'model bytes differ'):
                verify_model_files(install['model_manifest_path'])

    def test_reused_pid_and_wrong_gpu_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, install, identity = self.fixture(Path(tmp))
            with self.assertRaisesRegex(ValueError, 'process identity'):
                self.verify(path, install, dict(identity, start_ticks='456'))
            with self.assertRaisesRegex(ValueError, 'GPU UUID'):
                self.verify(path, install, identity, environment={'CUDA_VISIBLE_DEVICES': 'GPU-Quadro'})

    def test_revision_api_root_and_context_mismatch_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, install, identity = self.fixture(Path(tmp))
            with self.assertRaisesRegex(ValueError, 'revision'):
                self.verify(path, install, identity, revision='different')
            for root, length in [('/different', 4096), (install['model_path'], 8192)]:
                with self.assertRaisesRegex(ValueError, 'API root/context'):
                    self.verify(path, install, identity, api={'data': [{'id': install['model'], 'root': root, 'max_model_len': length}]})

    def test_launch_records_are_retained_across_restarts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, install, _ = self.fixture(Path(tmp))
            before = json.loads(path.read_text())['immutable_snapshot']
            old = Path(before['path']).read_bytes()
            changed = copy.deepcopy(install); changed['launch']['pid'] = 456
            publish_installation(Path(tmp), changed)
            after = json.loads(path.read_text())['immutable_snapshot']
            self.assertNotEqual(before['path'], after['path'])
            self.assertEqual(Path(before['path']).read_bytes(), old)
            self.assertEqual(len(json.loads(path.with_name('local_installation_history.json').read_text())['snapshots']), 2)

    def test_mutable_latest_record_cannot_override_immutable_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, install, identity = self.fixture(Path(tmp))
            latest = json.loads(path.read_text()); latest['launch']['pid'] = 999
            path.write_text(json.dumps(latest))
            with self.assertRaisesRegex(ValueError, 'retained snapshot'):
                self.verify(path, install, identity)

    def test_environment_lock_and_model_manifest_tampering_are_rejected(self):
        for field in ['requirements_path', 'model_manifest_path']:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                path, install, identity = self.fixture(Path(tmp))
                with Path(install[field]).open('a') as stream: stream.write(' ')
                with self.assertRaisesRegex(ValueError, 'changed after launch'):
                    self.verify(path, install, identity)

    def test_compatibility_patch_source_and_reproduction_script_tampering_rejected(self):
        for changed in ['source', 'script']:
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as tmp:
                path, install, identity = self.fixture(Path(tmp))
                patch_record = install['compatibility_patch']
                target = patch_record['manifest']['files'][0]['path'] if changed == 'source' else patch_record['patch_script_path']
                with Path(target).open('a') as stream: stream.write('changed')
                with self.assertRaisesRegex(ValueError, 'compatibility patch.*checksum mismatch'):
                    self.verify(path, install, identity)


    def test_record_and_live_structured_output_config_must_both_match(self):
        for component in ('manifest','argv'):
            with self.subTest(component=component),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);path,install,identity=self.fixture(root)
                changed=copy.deepcopy(install)
                disabled={'backend':'xgrammar','disable_any_whitespace':False}
                if component=='manifest':changed['structured_outputs_config']=disabled
                else:
                    argv=changed['launch']['argv'];argv[argv.index('--structured-outputs-config')+1]=json.dumps(disabled)
                publish_installation(root,changed)
                current_identity=changed['launch']['process_identity']
                with self.assertRaisesRegex(ValueError,'configuration mismatch'):
                    self.verify(path,changed,current_identity)

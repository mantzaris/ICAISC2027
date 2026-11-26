"""Download the frozen model revision without replacing recorded study metadata."""
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path

import torch
from huggingface_hub import snapshot_download


def main():
    root=Path(__file__).resolve().parents[1]
    protocol=json.loads((root/'preregistration.json').read_text())
    manifest_path=root/'runtime/model_manifest.json'
    expected=protocol['model_file_sha256']['runtime/model_manifest.json']
    if hashlib.sha256(manifest_path.read_bytes()).hexdigest()!=expected:
        raise RuntimeError('Restore the committed frozen model manifest before reproducing')
    record=json.loads(manifest_path.read_text())
    if not torch.cuda.is_available(): raise RuntimeError('CUDA is mandatory')
    if torch.__version__!=record['torch']:
        raise RuntimeError(f"Expected torch {record['torch']}; found {torch.__version__}")
    locked=dict(line.split('==',1) for line in (root/'runtime/requirements.lock.txt').read_text().splitlines() if '==' in line)
    for package in ('vllm','transformers','tokenizers','xgrammar','safetensors','Jinja2'):
        actual=version(package)
        if actual!=locked[package]:
            raise RuntimeError(f'Expected {package} {locked[package]}; found {actual}')
    snapshot=snapshot_download(record['model_id'],revision=record['revision'],
        allow_patterns=['*.json','*.safetensors','*.txt','*.model','README.md','LICENSE'])
    runtime=root/'.runtime';runtime.mkdir(exist_ok=True)
    (runtime/'model_path.txt').write_text(snapshot+'\n')
    actual={'model_id':record['model_id'],'revision':record['revision'],
            'python':platform.python_version(),'torch':torch.__version__,
            'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(),
            'compute_capability':torch.cuda.get_device_capability(),
            'scope':'Reproduction host metadata; original manifest remains unchanged.'}
    (root/'runtime/reproduction_host.json').write_text(json.dumps(actual,indent=2)+'\n')
    print(json.dumps(actual,indent=2))


if __name__=='__main__': main()

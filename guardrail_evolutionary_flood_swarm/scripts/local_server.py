#!/usr/bin/env python3
"""Start/status/stop only the project's pinned loopback Qwen server."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

PROJECT=Path(__file__).resolve().parents[1]
STATE=PROJECT/'work/local_gpu_setup/server.json'
MODEL=PROJECT/'data/manifests/local_model.json'
INSTALL=PROJECT/'data/manifests/local_installation.json'
sys.path.insert(0,str(PROJECT/'src'))
from gprme.installation import verify_model_files, publish_installation, process_identity, atomic_json, verify_compatibility_patch, STRUCTURED_OUTPUTS_CONFIG

def save(path, value):
    atomic_json(path,value)

def proc_identity(pid):
    return process_identity(pid)

def live(state):
    try: return proc_identity(state['pid'])==state['process_identity']
    except (FileNotFoundError,ProcessLookupError): return False

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['start','status','stop'])
    parser.add_argument('--eager',action='store_true')
    args=parser.parse_args()
    state=json.loads(STATE.read_text()) if STATE.exists() else None
    if args.command=='status':
        print(json.dumps({'state':state,'process_matches':bool(state and live(state))},indent=2)); return
    if args.command=='stop':
        if state and live(state):
            import signal
            os.kill(state['pid'],signal.SIGTERM)
            state.update(stop_requested_utc=datetime.now(timezone.utc).isoformat())
            save(STATE,state)
            print('SIGTERM sent to matching project server',state['pid'])
        else: print('No matching project server; no process signalled.')
        return
    if state and live(state): raise RuntimeError('project server already exists')
    with socket.socket() as sock:
        try: sock.bind(('127.0.0.1',8000))
        except OSError as error: raise RuntimeError('port 8000 occupied; preserving existing listener') from error
    model=json.loads(MODEL.read_text())
    if model['status']!='all_files_verified_against_upstream': raise RuntimeError('unverified model snapshot')
    compatibility_patch=verify_compatibility_patch(PROJECT/'data/manifests/vllm_uuid_patch.json',PROJECT/'scripts/patch_vllm_uuid.py')
    print('Rehashing pinned model snapshot before launch',flush=True)
    model_file_verification=verify_model_files(MODEL)
    inventory=subprocess.check_output(['nvidia-smi','--query-gpu=uuid,name,memory.total,memory.used,driver_version','--format=csv,noheader,nounits'],text=True)
    cards=[[v.strip() for v in line.split(',')] for line in inventory.strip().splitlines()]
    matches=[c for c in cards if c[1]=='NVIDIA RTX 5000 Ada Generation']
    if len(matches)!=1: raise RuntimeError('expected exactly one RTX 5000 Ada')
    uuid,name,total,used,driver=matches[0]
    if float(used)+float(total)*.70>float(total)-1024: raise RuntimeError('insufficient free GPU memory/headroom; preserving unrelated workload')
    environment=dict(os.environ,CUDA_VISIBLE_DEVICES=uuid,CUDA_DEVICE_ORDER='PCI_BUS_ID',
        HF_HOME=str(PROJECT/'cache/huggingface'),XDG_CACHE_HOME=str(PROJECT/'cache'),
        TORCH_HOME=str(PROJECT/'cache/torch'),TRITON_CACHE_DIR=str(PROJECT/'cache/triton'),
        VLLM_CACHE_ROOT=str(PROJECT/'cache/vllm'),TMPDIR=str(PROJECT/'cache/tmp'),
        VLLM_RPC_BASE_PATH='cache/tmp',
        HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',VLLM_NO_USAGE_STATS='1',DO_NOT_TRACK='1',
        OMP_NUM_THREADS='4',TOKENIZERS_PARALLELISM='false',PYTHONDONTWRITEBYTECODE='1')
    python=PROJECT/'.venv/bin/python'
    smoke="import torch,json; assert torch.cuda.device_count()==1; assert 'RTX 5000 Ada' in torch.cuda.get_device_name(); x=torch.ones((128,128),device='cuda',dtype=torch.bfloat16); y=x@x; assert bool((y==128).all()); print(json.dumps({'torch':torch.__version__,'cuda_runtime':torch.version.cuda,'gpu':torch.cuda.get_device_name(),'bf16_matmul_verified':True,'compute_capability':torch.cuda.get_device_capability()}))"
    compatibility=json.loads(subprocess.check_output([str(python),'-c',smoke],env=environment,text=True))
    freeze=subprocess.check_output([str(python),'-m','pip','freeze'],text=True)
    (PROJECT/'configs/local_gpu_requirements.lock').write_text(freeze)
    argv=[str(python),'-m','vllm.entrypoints.openai.api_server','--model',model['local_path'],
          '--tokenizer',model['local_path'],'--served-model-name',model['model'],'--dtype','bfloat16',
          '--max-model-len','4096','--max-num-seqs','2','--gpu-memory-utilization','0.70',
          '--max-num-batched-tokens','4096','--host','127.0.0.1','--port','8000',
          '--disable-log-requests','--structured-outputs-config',
          json.dumps(STRUCTURED_OUTPUTS_CONFIG,separators=(',',':'))]
    if args.eager: argv.append('--enforce-eager')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    log_path=PROJECT/'work/local_gpu_setup'/f'server-{stamp}.log'
    with log_path.open('x') as log:
        child=subprocess.Popen(argv,env=environment,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,cwd=PROJECT)
    # Allow exec to replace the subprocess image before recording /proc identity.
    time.sleep(.2)
    state={'pid':child.pid,'process_identity':proc_identity(child.pid),'started_utc':stamp,
           'gpu_uuid':uuid,'argv':argv,'log_path':str(log_path),'status':'starting'}
    save(STATE,state)
    installation={'status':'cuda_smoke_verified_server_starting','compatibility':compatibility,'compatibility_patch':compatibility_patch,
                  'model':model['model'],'model_revision':model['model_revision'],'tokenizer_revision':model['tokenizer_revision'],
                  'model_path':model['local_path'],'model_manifest_sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),
                  'model_manifest_path':str(MODEL),'model_file_verification':model_file_verification,
                  'requirements_sha256':hashlib.sha256(freeze.encode()).hexdigest(),
                  'requirements_path':str(PROJECT/'configs/local_gpu_requirements.lock'),
                  'gpu_uuid':uuid,'gpu_name':name,'gpu_total_mib':float(total),'driver_version':driver,
                  'dtype':'bfloat16','context_tokens':4096,'concurrency':2,'gpu_memory_utilization':.7,
                  'launch':state,'remote_inference':False,
                  'structured_outputs_config':STRUCTURED_OUTPUTS_CONFIG}
    publish_installation(PROJECT,installation)
    print(json.dumps(state,indent=2),flush=True)
    for _ in range(600):
        if child.poll() is not None:
            state.update(status='failed',exit_code=child.returncode); save(STATE,state)
            installation['status']='server_start_failed'; installation['launch']=state; publish_installation(PROJECT,installation)
            raise RuntimeError('server exited; retained '+str(log_path))
        try:
            with urlopen('http://127.0.0.1:8000/v1/models',timeout=2) as response: models=json.load(response)
            match=[m for m in models['data'] if m['id']==model['model']]
            if len(match)!=1 or match[0].get('root')!=model['local_path'] or match[0].get('max_model_len')!=4096: raise RuntimeError('server model root mismatch')
            state['status']='ready'; save(STATE,state)
            installation.update(status='local_server_ready',server_models=models,launch=state)
            publish_installation(PROJECT,installation)
            print('LOCAL SERVER READY',flush=True); return
        except (OSError,ValueError): time.sleep(1)
    state['status']='readiness_timeout'; save(STATE,state)
    installation.update(status='server_readiness_timeout',launch=state); publish_installation(PROJECT,installation)
    raise TimeoutError('server readiness timeout; process and logs retained for inspection')

if __name__=='__main__': main()

#!/usr/bin/env python3
"""Reproducible vLLM 0.11 UUID compatibility patch; keep UUID-only exposure.

The upstream issue is https://github.com/vllm-project/vllm/issues/32569 .
Current upstream NVML platforms resolve UUIDs; this narrow development backport
also preserves UUID strings when v0.11 chooses the engine worker's device list.
No inference kernels, weights, dtypes, scheduling or RNG are changed.
"""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import sys

PROJECT=Path(__file__).resolve().parents[1]
PACKAGE=Path(importlib.metadata.distribution('vllm').locate_file('vllm'))
OLD_INTERFACE='''            return int(physical_device_id)
'''
NEW_INTERFACE='''            # GPRME_UUID_COMPAT_V1: full CUDA UUIDs stay in the environment.
            if cls.device_control_env_var == "CUDA_VISIBLE_DEVICES" and physical_device_id.startswith("GPU-"):
                import pynvml
                pynvml.nvmlInit()
                try:
                    handle = pynvml.nvmlDeviceGetHandleByUUID(physical_device_id)
                    return pynvml.nvmlDeviceGetIndex(handle)
                finally:
                    pynvml.nvmlShutdown()
            return int(physical_device_id)
'''
OLD_WORKER='''    try:
        value = ",".join(
            str(current_platform.device_id_to_physical_device_id(i))
'''
NEW_WORKER='''    # GPRME_UUID_COMPAT_V1: retain UUID selectors in spawned CUDA workers.
    selectors = os.environ.get(device_control_env_var, "").split(",")
    if device_control_env_var == "CUDA_VISIBLE_DEVICES" and selectors and all(s.startswith("GPU-") for s in selectors):
        start, end = local_dp_rank * world_size, (local_dp_rank + 1) * world_size
        if len(selectors[start:end]) != world_size:
            raise ValueError("CUDA UUID selector range is incomplete")
        return ",".join(selectors[start:end])
    try:
        value = ",".join(
            str(current_platform.device_id_to_physical_device_id(i))
'''

def main():
    if importlib.metadata.version('vllm')!='0.11.0': raise RuntimeError('patch is only for pinned vLLM 0.11.0')
    manifest_path=PROJECT/'data/manifests/vllm_uuid_patch.json'
    if manifest_path.exists():
        manifest=json.loads(manifest_path.read_text())
        if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=manifest['patch_script_sha256']: raise RuntimeError('patch reproduction script differs')
        for row in manifest['files']:
            if hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()!=row['patched_sha256']: raise RuntimeError('installed patch differs')
            if hashlib.sha256(Path(row['backup']).read_bytes()).hexdigest()!=row['original_sha256']: raise RuntimeError('original patch source backup differs')
        print('existing patch verified'); return
    patches=[('platforms/interface.py',OLD_INTERFACE,NEW_INTERFACE),('v1/engine/utils.py',OLD_WORKER,NEW_WORKER)]
    prepared=[]
    for relative,old,new in patches:
        path=PACKAGE/relative; original=path.read_bytes(); text=original.decode()
        if text.count(old)!=1: raise RuntimeError('unexpected upstream source: '+relative)
        expected_original={'platforms/interface.py':'ff142312173c173dae20a8303cd10f9c29fa255862396655b6888d2fdb73fae5',
                           'v1/engine/utils.py':'8b43ee1ce71e531e4c6aca80a8a06489b15d550bf2bab25e042266b7b429c1c0'}
        if hashlib.sha256(original).hexdigest()!=expected_original[relative]: raise RuntimeError('unexpected upstream source checksum: '+relative)
        prepared.append((path,original,text.replace(old,new).encode(),relative))
    rows=[]
    backup=PROJECT/'work/local_gpu_setup/vllm_original'; backup.mkdir(exist_ok=True)
    for path,original,patched,relative in prepared:
        saved=backup/relative.replace('/','_'); saved.write_bytes(original)
        path.write_bytes(patched)
        rows.append({'path':str(path),'relative':relative,'original_sha256':hashlib.sha256(original).hexdigest(),
                     'patched_sha256':hashlib.sha256(patched).hexdigest(),'backup':str(saved)})
    manifest={'version':'0.11.0+gprme.uuid1','reason':'full UUID handling and preservation in child workers',
              'upstream_issue':'https://github.com/vllm-project/vllm/issues/32569','files':rows,
              'patch_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    manifest_path.write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    print(json.dumps(manifest,indent=2))

if __name__=='__main__': main()

"""Run/reuse 12 complete CPU-reference development episodes, retaining raw evidence.

This is not the 1,000-request GPU pilot or a confirmatory comparison.
"""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time
import platform
import argparse

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--retry-infrastructure',action='store_true')
args=parser.parse_args()
project=Path('guardrail_evolutionary_flood_swarm')
source={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((project/'src/gprme').glob('*.py'))}
source_hash=hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest()
batch=project/'work/reference_checks'/source_hash[:16]
batch.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,PYTHONPATH=str(project/'src'),PYTHONDONTWRITEBYTECODE='1')
rows=[]; started=time.monotonic()
for bodies in (8,16,24):
    for regime in ('healthy','mixed'):
        for seed in (0,1):
            stem=f'n{bodies}-{regime}-seed{seed}'
            attempt=0
            while True:
                out=batch/f'{stem}-attempt{attempt}'
                if not out.exists(): break
                manifest=out/'manifest.json'; metrics=out/'metrics.json'
                if manifest.exists() and metrics.exists():
                    saved=json.loads(manifest.read_text())
                    if saved['status']=='completed' and saved['source_file_sha256']==source:
                        break
                    if saved['status'] in ('correctness_failed','execution_failed'):
                        raise RuntimeError(f'Non-retryable episode failure: {out}; inspect and version correction')
                    if saved['status']!='infrastructure_failed' or not args.retry_infrastructure:
                        raise RuntimeError(f'Unresolved attempt: {out}; inspect before explicit infrastructure retry')
                else:
                    raise RuntimeError(f'Unresolved partial attempt: {out}; preserve and inspect')
                attempt+=1
            if not out.exists():
                cmd=[sys.executable,'-m','gprme.cli','episode','--backend','classical','--bodies',str(bodies),'--regime',regime,'--seed',str(seed),'--out',str(out)]
                result=subprocess.run(cmd,env=env,capture_output=True,text=True)
                (out/'runner_stdout.txt').write_text(result.stdout)
                (out/'runner_stderr.txt').write_text(result.stderr)
                if result.returncode:
                    rows.append({'bodies':bodies,'regime':regime,'seed':seed,'status':'infrastructure_failed','path':str(out)})
                    print(stem,'FAILED',flush=True); continue
            manifest_record=json.loads((out/'manifest.json').read_text())
            if manifest_record['source_file_sha256']!=source:
                raise RuntimeError('Source changed during batch; keep this attempt and start a stable batch')
            metrics=json.loads((out/'metrics.json').read_text())
            rows.append({'bodies':bodies,'regime':regime,'seed':seed,'attempt':attempt,'path':str(out),'metrics_sha256':hashlib.sha256((out/'metrics.json').read_bytes()).hexdigest(),**metrics})
            print(stem,'completed',f"C={metrics['completion']:.3f}",f"steps={metrics['physics_steps']}",flush=True)
report={'status':'development_only','purpose':'Complete CPU-reference integration checks; no LLM or VMAS/Gazebo claims',
        'namespace':'PILOT_REFERENCE_V1','source_sha256':source_hash,'source_files':source,
        'python':platform.python_version(),'platform':platform.platform(),
        'batch_wall_seconds':time.monotonic()-started,'rows':rows,'gpu_work_launched':False,
        'raw_evidence_location':str(batch),'remote_persistent_evidence':None,
        'caution':'CPU completion scores describe an untuned development controller in a preliminary synthetic reference environment; not scientific hypothesis tests.'}
output=project/'data/manifests/reference_checks.json'
output.write_text(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n')
print('Wrote',output)
if len(rows)!=12 or any(r.get('status')!='completed' for r in rows):
    raise SystemExit(2)

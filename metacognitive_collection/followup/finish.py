"""Execute the frozen evaluation, audit it, and derive reproducible figure data."""
import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    protocol=json.loads((ROOT/'followup/protocol.json').read_text())
    for name,digest in protocol['analysis_hashes'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    out=ROOT/'followup/results';out.mkdir(exist_ok=True)
    status={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'status':'running','completed_steps':[],
            'protocol_sha256':hashlib.sha256((ROOT/'followup/protocol.json').read_bytes()).hexdigest()}
    path=out/'pipeline_status.json'
    commands=[
        ('evaluation',['-m','followup.run','--schedule','followup/configs/evaluation.json','--batch-size','64']),
        ('analysis',['-m','followup.report','--schedule','followup/configs/evaluation.json','--output','followup/results/evaluation','--evaluation']),
        ('replay',['-m','followup.replay']),
        ('figure_data',['-m','followup.figure_data']),
        ('figures',['-m','followup.plot_figures'])]
    for name,args in commands:
        status['active_step']=name;path.write_text(json.dumps(status,indent=2)+'\n')
        print(json.dumps({'pipeline_step':name,'state':'starting'}),flush=True)
        try: subprocess.run([sys.executable,*args],cwd=ROOT,check=True)
        except BaseException as error:
            status.update(status='failed',error=str(error));path.write_text(json.dumps(status,indent=2)+'\n')
            raise
        status['completed_steps'].append(name)
    claims=json.loads((out/'evaluation/claims.json').read_text())
    replay=json.loads((out/'replay.json').read_text())
    for key in ('episodes','decisions','generations'): assert claims[key]==protocol['expected'][key]
    for key in ('episodes','decisions'): assert replay[key]==claims[key]
    assert replay['prompt_checks']==claims['generations'] and replay['status']=='passed'
    assert replay['invalid_outputs']==claims['invalid_generations']
    status.update(status='complete',active_step=None,completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  episodes=claims['episodes'],decisions=claims['decisions'],generations=claims['generations'])
    path.write_text(json.dumps(status,indent=2)+'\n')
    (out/'pipeline_completion.json').write_text(json.dumps(status,indent=2)+'\n')
    print(json.dumps(status),flush=True)


if __name__=='__main__': main()

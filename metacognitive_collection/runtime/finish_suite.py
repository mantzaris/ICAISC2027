"""Sequential frozen rollouts, probes, audits, analysis, and figure production."""
import json
import subprocess
import sys
import time
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    protocol=json.loads((root/'preregistration.json').read_text())
    stages=[('rollouts',['-m','runtime.run_suite','--schedule','configs/evaluation_schedule.json','--batch-size',str(protocol['batch_size'])]),
            ('same_history_probes',['-m','analysis.probes']),
            ('extract',['-m','analysis.extract','--catalog','configs/result_catalog.json']),
            ('replay',['-m','analysis.replay']),
            ('statistics',['-m','analysis.report']),
            ('secondary_tables',['-m','analysis.landmarks']),
            ('traces',['-m','analysis.select_traces']),
            ('figures',['-m','analysis.plot_figures']),
            ('paper_tables',['-m','analysis.paper_tables'])]
    status={'started_unix':time.time(),'stages':[]}
    path=root/'.runtime/pipeline_status.json'
    for name,args in stages:
        entry={'stage':name,'started_unix':time.time(),'status':'running'}
        status['stages'].append(entry);path.write_text(json.dumps(status,indent=2)+'\n')
        print(json.dumps({'pipeline_stage':name,'status':'running'}),flush=True)
        result=subprocess.run([sys.executable,'-u',*args],cwd=root)
        entry.update(completed_unix=time.time(),exit_code=result.returncode,status='complete' if result.returncode==0 else 'failed')
        path.write_text(json.dumps(status,indent=2)+'\n')
        if result.returncode: raise SystemExit(result.returncode)
    status.update(completed_unix=time.time(),status='complete')
    path.write_text(json.dumps(status,indent=2)+'\n')
    (root/'results/pipeline_completion.json').write_text(json.dumps(status,indent=2)+'\n')

if __name__=='__main__': main()

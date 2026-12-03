#!/usr/bin/env python3
"""Stop only this replication's owned server when every frozen episode closes."""
import argparse,hashlib,json,re,subprocess,sys,time
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from gprme.installation import process_identity

def live(pid):
    p=Path('/proc')/str(pid)/'stat'
    return p.exists() and p.read_text().split(') ',1)[1].split()[0]!='Z'
def main(bundle,out):
    cfg=json.loads((bundle/'configuration.json').read_text());state_path=ROOT/'work/local_gpu_setup/server.json';state=json.loads(state_path.read_text())
    assert state['status']=='ready' and process_identity(state['pid'])==state['process_identity']
    assert state['gpu_uuid']==cfg['worker_contract']['gpu_uuid']
    log=Path(state['log_path']).read_text();engine_ids=set(map(int,re.findall(r'EngineCore[^\n]*?pid=(\d+)',log)))
    assert len(engine_ids)==1,engine_ids
    engine=engine_ids.pop();engine_identity=process_identity(engine)
    started={'api_pid':state['pid'],'api_identity':state['process_identity'],'engine_pid':engine,'engine_identity':engine_identity,'bundle':str(bundle),'waiting_for':'all_prespecified_rows_closed'}
    out.mkdir(exist_ok=True);(out/'shutdown_watch.json').write_text(json.dumps(started,indent=2)+'\n')
    closure=Path(cfg['run_root'])/'study_complete.json'
    while not closure.exists():time.sleep(2)
    closed=json.loads(closure.read_text());assert closed['status']=='all_prespecified_rows_closed' and len(closed['results'])==352 and closed['costs']['requests']==224
    current=json.loads(state_path.read_text());assert current['pid']==state['pid'] and process_identity(current['pid'])==state['process_identity'] and process_identity(engine)==engine_identity
    with urlopen('http://127.0.0.1:8000/metrics',timeout=10) as r:metrics=r.read()
    (out/'server_metrics.txt').write_bytes(metrics)
    text=metrics.decode()
    for metric in ('num_requests_running','num_requests_waiting'):
        values=re.findall(r'^vllm:'+metric+r'\{[^\n]+\}\s+([0-9.eE+-]+)$',text,re.M);assert values and all(float(v)==0 for v in values)
    with (out/'server_shutdown.log').open('x') as f:subprocess.run([sys.executable,str(ROOT/'scripts/local_server.py'),'stop'],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
    for _ in range(60):
        if not live(current['pid']) and not live(engine):break
        time.sleep(1)
    assert not live(current['pid']) and not live(engine),'owned processes did not exit after graceful stop'
    subprocess.run([sys.executable,str(ROOT/'scripts/record_execution_server_window.py'),'--bundle',str(bundle),'--engine-pid',str(engine),'--out',str(out/'server_window0.json')],cwd=ROOT,check=True)
    print(json.dumps({'status':'closed_rows_server_stopped_and_energy_recorded','api_pid':current['pid'],'engine_pid':engine}),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.bundle.resolve(),a.out.resolve())

#!/usr/bin/env python3
"""Sequential compact GPU searches, after complete original pilot closure.

No failure retries. Only a fresh queue or explicitly inspected sealed resume is
allowed. A waiting process owns no GPU client and cannot inspect pilot prefixes.
"""
import argparse,fcntl,json,os,shlex,subprocess,sys,time
from pathlib import Path
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(os.environ['GPRME_COMPACT_SOURCE']) if os.environ.get('GPRME_COMPACT_SOURCE') else ROOT/'src'))
from gprme.orchestration import read,once,reference,checksum,checked,require
from gprme.jobs import _atomic
from gprme.compact_scope import protocol


def run(queue_path,wait_for_pilot=False,resume=False):
    queue_path=Path(queue_path).resolve();queue=read(queue_path);out=queue_path.parent
    scope=protocol(queue['compact_protocol'])
    if not os.environ.get('GPRME_COMPACT_SOURCE'):
        captured=out/'run_compact_search_queue.py'
        if not captured.exists():captured.write_bytes(Path(__file__).read_bytes())
        require(checksum(captured)==checksum(__file__),'queue controller changed; explicit new version required')
        env=dict(os.environ,GPRME_PROJECT_ROOT=str(ROOT),GPRME_COMPACT_SOURCE=str(Path(queue['items'][0]['directory'])/'source'),PYTHONDONTWRITEBYTECODE='1')
        command=[sys.executable,str(captured),'--queue',str(queue_path),'--execute']
        if wait_for_pilot:command.append('--wait-for-pilot')
        if resume:command.append('--resume-sealed')
        return subprocess.run(command,env=env,check=True).returncode
    with (out/'queue.lock').open('a+b') as lock:
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        state_path=out/'queue_state.json'
        if state_path.exists():
            require(resume,'queue already started; review before explicit sealed resume')
            state=read(state_path);require(state['queue_sha256']==checksum(queue_path),'queue declaration changed')
        else:
            state={'schema':'gprme.compact_search_queue_state.v1','status':'waiting_for_original_pilot','queue_sha256':checksum(queue_path),'items':[],'automatic_retry':False,'pid':os.getpid(),'started_time_ns':time.time_ns()}
            _atomic(state_path,state)
        pilot=Path(queue['original_descriptor_run']);result=pilot/'pilot/result.json'
        while not result.exists():
            require(wait_for_pilot,'original descriptor pilot is not fully closed')
            time.sleep(30)
        result_doc=read(result);require(result_doc['status']=='completed_actual_descriptor_pilot' and result_doc['declared_evaluations']==19 and not result_doc['costs']['unknown'],'original pilot incomplete/unknown work')
        audit=Path(queue['original_descriptor_audit'])
        if not audit.exists():
            with (out/'original_descriptor_audit.log').open('xb') as log:
                subprocess.run([sys.executable,str(ROOT/'analysis/audit_descriptor_pilot.py'),'--run',str(pilot),'--out',str(audit)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
        a=read(audit);require(a['status']=='closed_descriptor_pilot_independently_audited','independent pilot audit failed')
        edge_out=ROOT/'data/manifests/descriptor_pilot_v1/post_completion'
        if not (edge_out/'edge_preparation.json').exists():
            subprocess.run([sys.executable,str(ROOT/'scripts/prepare_descriptor_pilot.py'),'--edge-launch',str(ROOT/'data/manifests/descriptor_pilot_v1/execution.json'),'--out',str(edge_out)],cwd=ROOT,check=True)
        if not (edge_out/'empirical_edges.json').exists():
            with (out/'original_edge_analysis.log').open('xb') as log:
                subprocess.run(shlex.split(read(edge_out/'edge_preparation.json')['command']),cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
        once(out/'original_pilot_prerequisite.json',{'result':reference(result),'audit':reference(audit),'original_edges':reference(edge_out/'empirical_edges.json'),'compact_grid_unchanged':scope['search']['edges'],'claims_original_edge_gate_passed':False})
        state['status']='running';_atomic(state_path,state)
        for item in queue['items']:
            directory=Path(item['directory']);cfg=checked(item['configuration'])
            require(checksum(item['captured_launcher']['path'])==item['captured_launcher']['sha256'],'captured launcher changed')
            totals={'gpu_seconds':0.,'requests':0,'input_tokens':0,'output_tokens':0}
            for prior in queue['items']:
                cp=Path(prior['directory'])/'search/physical_costs.json'
                if cp.exists():
                    c=read(cp);require(not c['unknown'],'unknown usage prevents another search')
                    for key in totals:totals[key]+=c['observed_costs'][key]
            done=directory/'compact_search_complete.json'
            if done.exists():
                require(resume,'completed work requires explicit sealed resume')
                receipt=read(done);checked(receipt['final_checkpoint']);checked(receipt['costs']);continue
            import shutil
            require(shutil.disk_usage(out).free>=cfg['minimum_free_bytes'],'storage floor prevents next search')
            require(totals['gpu_seconds']+cfg['gpu_budget_seconds']<=scope['resources']['gpu_admission_seconds'],'global GPU admission cap')
            require(totals['requests']+6*(8*96+1)<=scope['resources']['future_model_request_reserve'],'global request reservation cap')
            command=[sys.executable,str(directory/'run_descriptor_search.py'),'--config',str(directory/'configuration.json'),'--stage','search','--execute']
            if (directory/'search/HEAD.json').exists():
                require(resume,'partially started search requires explicit reviewed resume');command.append('--resume-sealed')
            env=dict(os.environ,GPRME_FROZEN_LAUNCH=str(directory),GPRME_PROJECT_ROOT=str(ROOT),PYTHONPATH=str(directory/'source'),PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
            event={'id':item['id'],'status':'running','configuration':item['configuration'],'started_time_ns':time.time_ns()}
            state['items'].append(event);_atomic(state_path,state)
            try:
                with (directory/'launch.log').open('ab') as log:
                    process=subprocess.Popen(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT);event['pid']=process.pid;_atomic(state_path,state)
                    rc=process.wait();log.flush();os.fsync(log.fileno());require(rc==0,'search process failed; no automatic retry')
                head=read(directory/'search/HEAD.json');checkpoint=checked(head);search=checkpoint['search'];costs=read(directory/'search/physical_costs.json')
                require(len(search['history'])==6 and search['pending'] is None and not costs['unknown'],'search budget incomplete or usage unresolved')
                receipt={'schema':'gprme.compact_search_completed.v1','status':'completed_six_attempt_compact_search','configuration':item['configuration'],'final_checkpoint':head,'costs':reference(directory/'search/physical_costs.json'),'proposal_attempts':6,'closed_time_ns':time.time_ns()}
                once(done,receipt);event.update(status='completed',completion=reference(done));_atomic(state_path,state)
            except BaseException as error:
                event.update(status='requires_inspection',error={'type':type(error).__name__,'message':str(error)});state['status']='requires_inspection';_atomic(state_path,state);raise
        state['status']='all_six_compact_searches_completed';state['finished_time_ns']=time.time_ns();_atomic(state_path,state)
        print(json.dumps({'status':state['status'],'queue_state':reference(state_path)}),flush=True)

if __name__=='__main__':
    os.chdir(ROOT);p=argparse.ArgumentParser();p.add_argument('--queue',required=True);p.add_argument('--execute',action='store_true');p.add_argument('--wait-for-pilot',action='store_true');p.add_argument('--resume-sealed',action='store_true');a=p.parse_args()
    if not a.execute:raise SystemExit('Explicit --execute required')
    run(a.queue,a.wait_for_pilot,a.resume_sealed)

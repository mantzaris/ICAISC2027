#!/usr/bin/env python3
"""Run declared compact validation, freeze its selections, then the fixed matrix."""
import argparse,fcntl,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))

def main():
    p=argparse.ArgumentParser();p.add_argument('--bundle',required=True);p.add_argument('--execute',action='store_true');p.add_argument('--wait-for-search',action='store_true');p.add_argument('--resume-sealed',action='store_true');a=p.parse_args()
    if not a.execute:raise SystemExit('Explicit --execute required')
    bundle=Path(a.bundle).resolve();sys.path.insert(0,str(bundle/'source'))
    from gprme.aggregate import sha,checked,reference
    from gprme.orchestration import read,once
    from gprme.compact_scope import protocol,require
    from gprme.compact_evaluation import CompactWorker,CompactCoordinator,sealed_candidates,freeze_matrix,make_row,evaluation_rows,select_policies
    from gprme.selection_evaluation import source_inventory
    manifest=read(bundle/'bundle.json');cfg=checked(manifest['configuration']);scope=protocol(cfg['compact_protocol'])
    require(sha(manifest['runner']['path'])==manifest['runner']['sha256'],'captured evaluation runner changed')
    if Path(__file__).resolve()!=bundle/'run_compact_evaluation.py':
        env=dict(os.environ,GPRME_PROJECT_ROOT=str(ROOT),PYTHONPATH=str(bundle/'source'),PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
        cmd=[sys.executable,str(bundle/'run_compact_evaluation.py'),'--bundle',str(bundle),'--execute']
        if a.wait_for_search:cmd.append('--wait-for-search')
        if a.resume_sealed:cmd.append('--resume-sealed')
        return subprocess.run(cmd,env=env,cwd=ROOT,check=True).returncode
    require(source_inventory()==cfg['worker_contract']['source_sha256']==manifest['source_sha256'],'executed full source inventory changed')
    root=Path(cfg['run_root']);root.mkdir(parents=True,exist_ok=True)
    with (root/'study.lock').open('a+b') as lock:
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (root/'started.json').exists():require(a.resume_sealed,'existing study requires explicit reviewed sealed resume')
        else:once(root/'started.json',{'pid':os.getpid(),'bundle':reference(bundle/'bundle.json'),'started_time_ns':time.time_ns(),'automatic_retry':False})
        queue_dir=Path(cfg['search_queue']['path']).parent
        while True:
            state=read(queue_dir/'queue_state.json')
            if state['status']=='all_six_compact_searches_completed':break
            require(state['status'] in ('running','waiting_for_original_pilot'),'search queue failed/incomplete; no evaluation may proceed')
            require(a.wait_for_search,'all searches must close before validation');time.sleep(30)
        from gprme.installation import verify_installation
        e=cfg['worker_contract']['execution'];m=checked(cfg['local_model'])
        verification=verify_installation(cfg['installation']['path'],e['endpoint'],e['model'],e['model_revision'],e['tokenizer_revision'],m['local_path'])
        require(verification['installation']['gpu_uuid']==cfg['worker_contract']['gpu_uuid'],'verified GPU differs')
        initial=root/'installation_verification.json'
        if initial.exists():require(read(initial)['installation_sha256']==verification['installation_sha256'],'resumed installation differs')
        else:once(initial,verification)
        from uuid import uuid4
        once(root/'verification_receipts'/(uuid4().hex+'.json'),verification)
        from gprme.native_evaluation import validate_capabilities,verify_native_files
        validate_capabilities(cfg['native_capability_check'],{'worlds':[cfg['world_registry']['worlds'][x] for x in cfg['world_registry']['phase_order']['native']]},ROOT)
        verify_native_files(ROOT,checked(cfg['native_dependencies']))
        worker=CompactWorker(cfg,m['local_path'],ROOT)
        candidates,groups,lineage=sealed_candidates(cfg);rows=[]
        for i,wid in enumerate(cfg['world_registry']['phase_order']['validation']):
            for key,policy in candidates.items():rows.append(make_row(cfg,'validation',key,policy,wid,i))
        require(len(rows)<=48 and len(rows)>=24,'unexpected finalist matrix size')
        validation=root/'validation';freeze,matrix=freeze_matrix(cfg,validation,rows,candidates,'validation',{'search_completions':lineage,'groups':groups})
        results=CompactCoordinator(validation,cfg,freeze,matrix,worker,resume=a.resume_sealed).run()
        selected,receipts=select_policies(cfg,groups,candidates,results)
        once(root/'selected_policies.json',{'schema':'gprme.compact_selected_policies.v1','status':'selected_before_compact_test_outcomes','confirmatory':False,'validation_complete':reference(validation/'complete.json'),'policies':selected,'selection_receipts':receipts})
        evaluation=root/'evaluation';rows=evaluation_rows(cfg,selected);freeze,matrix=freeze_matrix(cfg,evaluation,rows,selected,'evaluation',{'selection':reference(root/'selected_policies.json')})
        results=CompactCoordinator(evaluation,cfg,freeze,matrix,worker,resume=a.resume_sealed).run()
        once(root/'study_complete.json',{'schema':'gprme.compact_experiments_complete.v1','status':'all_prospective_compact_rows_accounted','confirmatory':False,'validation':reference(validation/'complete.json'),'evaluation':reference(evaluation/'complete.json'),'selection':reference(root/'selected_policies.json'),'evaluation_rows':len(results),'executed_evaluation_episodes':sum(r['metrics']['metrics']['status']!='data_unavailable' for r in results),'data_unavailable_rows':sum(r['metrics']['metrics']['status']=='data_unavailable' for r in results),'analysis_and_manuscript_complete':False})
        print(json.dumps({'status':'all_prospective_compact_rows_accounted','receipt':reference(root/'study_complete.json')}),flush=True)
        analysis_dir=root/'analysis';analysis_dir.mkdir(exist_ok=True)
        for ref in cfg['analysis_sources'].values():require(sha(ref['path'])==ref['sha256'],'frozen analysis source changed')
        results_file=analysis_dir/'results.json';analyzer=cfg['analysis_sources']['analyze_compact_study_v1.py']
        env=dict(os.environ,GPRME_PROJECT_ROOT=str(ROOT),PYTHONPATH=str(bundle/'source'),PYTHONDONTWRITEBYTECODE='1')
        if not results_file.exists():
            with (analysis_dir/'audit.log').open('xb') as log:subprocess.run([sys.executable,analyzer['path'],'--bundle',str(bundle),'--out',str(results_file)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
        report=read(results_file);require(report['auditor_sha256']==analyzer['sha256'] and report['study_completion']['sha256']==sha(root/'study_complete.json'),'existing analysis does not match frozen source/evidence')
        publication=Path(cfg['published_results']);publication.parent.mkdir(parents=True,exist_ok=True)
        if publication.exists():require(sha(publication)==sha(results_file),'published result already exists with different bytes')
        else:
            with publication.open('xb') as f:f.write(results_file.read_bytes());f.flush();os.fsync(f.fileno())
        renderer=cfg['analysis_sources']['render_compact_figures_v1.py']
        with (analysis_dir/'figures.log').open('ab') as log:subprocess.run([sys.executable,renderer['path'],'--results',str(results_file),'--out',cfg['figure_output']],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
        once(root/'analysis_complete.json',{'status':'audited_compact_results_four_figures_two_tables','results':reference(publication),'figure_manifest':reference(Path(cfg['figure_output'])/'figure_manifest.json'),'manuscript_complete':False})
        print(json.dumps({'status':'audited_compact_results_four_figures_two_tables','receipt':reference(root/'analysis_complete.json')}),flush=True)

if __name__=='__main__':
    os.chdir(ROOT);main()

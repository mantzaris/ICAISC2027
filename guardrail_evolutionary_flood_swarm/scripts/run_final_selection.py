#!/usr/bin/env python3
"""No automatic launch: explicit source-frozen ordinary/fresh-probe stages."""
import argparse,importlib.util,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(os.environ.get('GPRME_SELECTION_PROJECT',Path(__file__).resolve().parents[1]))


def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=ROOT/'configs/final_selection_template.json')
    p.add_argument('--stage',choices=('check','ordinary','diagnostics','finalize'),default='check');p.add_argument('--execute',action='store_true');p.add_argument('--resume-sealed',action='store_true');a=p.parse_args()
    os.chdir(ROOT);cfg=json.loads(a.config.read_text())
    if cfg.get('status')!='prospectively_declared':
        print(json.dumps({'status':'blocked_before_validation_access','missing_prerequisites':cfg.get('missing_prerequisites',[]),'actual_model_requests':0,'policy_episodes':0},indent=2));return
    frozen=os.environ.get('GPRME_SELECTION_FROZEN');package=Path(frozen)/'source' if frozen else ROOT/'src';sys.path.insert(0,str(package))
    from gprme.aggregate import sha,read,checked,reference
    from gprme.selection import need,validate_design,validate_probe_registry,ValidationCoordinator,run_diagnostics,finalize_selection
    from gprme.selection_evaluation import ValidationWorker,source_inventory
    from gprme.orchestration import once
    need(cfg['launcher_sha256']==sha(__file__),'selection launcher changed')
    need(source_inventory()==cfg['worker_contract']['source_sha256'],'complete source differs from reviewed validation declaration')
    bank,manifest,policies,groups,rows=validate_design(cfg)
    worlds={(b,r):v['realizations'][str(r)] for b,v in bank['blocks'].items() for r in (0,1)};validate_probe_registry(cfg,worlds)
    resources=checked(cfg['resources'])
    for key in ('minimum_free_bytes','gpu_admission_seconds','episode_reservation_seconds','probe_gpu_admission_seconds','probe_reservation_seconds'):
        need(resources[key]==cfg[key],'resource receipt differs: '+key)
    local_model=checked(cfg['local_model']);checked(cfg['installation'])
    need(local_model['local_path']==cfg['worker_contract']['model_path'],'local tokenizer/model identity differs')
    if a.stage=='check':
        print(json.dumps({'status':'offline_complete_design_checks_passed','ordinary_jobs':len(rows),'actual_model_requests':0,'policy_episodes':0,'live_installation_not_checked':True}));return
    if not a.execute:raise SystemExit('Explicit --execute is required after complete prospective selection declaration')
    out=Path(cfg['run_directory']).resolve();need(ROOT/'work' in out.parents,'selection run must remain in project work')
    if not out.exists():out.mkdir(parents=True)
    elif not a.resume_sealed and frozen!=str(out):raise ValueError('existing run requires explicit sealed-only resume')
    if frozen!=str(out):
        from gprme.source_bundle import capture_source
        target=out/'source'
        inventory=capture_source(ROOT,target) if not target.exists() else {p.name:sha(p) for p in (target/'gprme').glob('*.py')}
        need(inventory==cfg['worker_contract']['source_sha256'],'captured source differs')
        once(out/'configuration.json',cfg);launcher=out/'run_final_selection.py'
        if not launcher.exists():launcher.write_bytes(Path(__file__).read_bytes())
        need(sha(launcher)==cfg['launcher_sha256'],'captured launcher differs')
        env=dict(os.environ,GPRME_SELECTION_FROZEN=str(out),GPRME_SELECTION_PROJECT=str(ROOT),PYTHONPATH=str(target),PYTHONDONTWRITEBYTECODE='1')
        command=[sys.executable,str(launcher),'--config',str(out/'configuration.json'),'--stage',a.stage,'--execute']
        if a.resume_sealed:command.append('--resume-sealed')
        subprocess.run(command,env=env,check=True);return
    worker=ValidationWorker(cfg,local_model['local_path'],cfg['worker_contract']['inputs_root'])
    coordinator=ValidationCoordinator(out,cfg,worker)
    if a.stage in ('ordinary','diagnostics'):
        # Every resume gets a fresh receipt; time-varying verification must never
        # overwrite or be equated to the initial timestamped verification.
        from gprme.installation import verify_installation
        from uuid import uuid4
        import shutil
        e=cfg['worker_contract']['execution']
        live=verify_installation(cfg['installation']['path'],e['endpoint'],e['model'],e['model_revision'],e['tokenizer_revision'],local_model['local_path'])
        need(live['installation_sha256']==cfg['worker_contract']['installation_sha256'],'actual installation differs')
        need(live['installation']['gpu_uuid']==cfg['worker_contract']['gpu_uuid'],'actual GPU differs from telemetry')
        once(out/'verification_receipts'/('installation-'+uuid4().hex+'.json'),live)
        jobroot=coordinator.store.root if a.stage=='ordinary' else out/'diagnostic_jobs'
        if not any(jobroot.glob('*/attempts.jsonl')):
            free=shutil.disk_usage(out).free;required=resources['ordinary_batch_required_free_bytes' if a.stage=='ordinary' else 'probe_batch_required_free_bytes']
            receipt={'stage':a.stage,'free_bytes':free,'required_free_bytes':required,'admitted':free>=required,'resources':cfg['resources'],
                'scope':'fresh forecast admission; already issued work drains and can overrun'}
            once(out/'verification_receipts'/('storage-'+uuid4().hex+'.json'),receipt);need(receipt['admitted'],'fresh full-stage storage forecast blocks first dispatch')
    if a.stage=='ordinary':result=coordinator.run(resume_sealed=a.resume_sealed)
    elif a.stage=='diagnostics':result=run_diagnostics(coordinator,resume_sealed=a.resume_sealed)
    else:result=finalize_selection(coordinator)
    print(json.dumps({'status':result['status'],'run_directory':str(out)},indent=2))
if __name__=='__main__':main()

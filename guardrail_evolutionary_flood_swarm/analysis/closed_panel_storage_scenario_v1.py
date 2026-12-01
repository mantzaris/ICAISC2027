#!/usr/bin/env python3
"""Hash/cost/size-only review of a fixed prefix; never reads scores for decisions."""
import argparse, hashlib, json, math, shutil
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
RUN = Path('work/descriptor_pilot_v1/20261201T141000Z')
KEYS = ['fb7323820b8dc3361529757c6955f144ba734e30ff7eaf5b20ae14acc49229ec',
        'a0a0524264a22505efb3ad0ca1381e588011a51ef2df51dd35d6bcff923ec269',
        'fba933ee34bcf8f584d8f14c11952c15ab1fd3d9901afa66b7944720f2b7b95a',
        '8c8c2c54e283bcc0b410f58a8f8b06f10d5e3ca1e6d772c4c98eb87c14d1f57d',
        '4a52848146dbcfcba8529fd69f902a88d387336f8f1d2503dbe0c8b5b822134c']
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path): return json.loads(Path(path).read_text())
def write_new(path,value):
    with Path(path).open('x') as out: json.dump(value,out,indent=2,sort_keys=True,allow_nan=False);out.write('\n')
def inspect():
    rows=[]
    for key in KEYS:
        job=ROOT/RUN/'evaluation/jobs'/key/'result.json'; record=read(job)
        assert record['job_key']==key and record['outcome']=='completed'
        matches=list((ROOT/RUN/'evaluation').glob('candidate-*-'+key[:12]));assert len(matches)==1
        candidate=matches[0];artifacts=record['metrics']['artifacts']
        for relative,expected in artifacts.items():
            path=candidate/relative
            assert path.is_relative_to(candidate) and '..' not in Path(relative).parts
            assert path.stat().st_size==expected['bytes'] and sha(path)==expected['sha256']
        files=[p for p in candidate.rglob('*') if p.is_file()]
        ordinary=[];probes=[]
        for role in ('healthy','partition','fault','mixed'):
            ordinary.append(sum(x['bytes'] for name,x in artifacts.items() if Path(name).parent==Path(role) and Path(name).name!='snapshot.json'))
        for role in ('partition','mixed'):
            for branch in (0,1):
                probes.append(sum(x['bytes'] for name,x in artifacts.items() if Path(name).parent==Path(role)/('probe-'+str(branch))))
        assert len(ordinary)==len(probes)==4 and all(x>0 for x in ordinary+probes)
        rows.append({'job_key':key,'candidate_directory':str(candidate.relative_to(ROOT)),
                     'result_path':str(job.relative_to(ROOT)),'result_sha256':sha(job),
                     'verified_artifacts':len(artifacts),'primary_files':len(files),
                     'primary_bytes':sum(p.stat().st_size for p in files),'ordinary_stage_bytes_excluding_snapshots':ordinary,
                     'probe_stage_bytes':probes,'costs':record['costs']})
    return rows

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--operations',type=Path,required=True);parser.add_argument('--scenario',type=Path,required=True);args=parser.parse_args()
    rows=inspect();now=datetime.now(timezone.utc).isoformat()
    operations={'schema':1,'status':'operational_integrity_only_active_batch_not_analyzed','recorded_utc':now,
      'analysis_sha256':sha(__file__),'run_directory':str(RUN),'sealed_candidates':rows,
      'observed_sealed_costs':{key:sum(row['costs'][key] for row in rows) for key in ('requests','input_tokens','output_tokens','gpu_seconds','cpu_seconds','wall_seconds')},
      'quality_or_descriptor_decisions':False,'whole_batch_complete':False,'required_candidates':19,
      'limits':['Fixed first five completed candidates only. Repeated genomes are not independent policy replicates.',
       'No scores, descriptor values or edge analysis influence this inventory or subsequent scientific choices.',
       'Active partial work and later closed candidates are excluded from these settled cost totals.']}
    write_new(args.operations,operations)
    panel_mean=sum(r['primary_bytes'] for r in rows)/5
    ordinary_mean=sum(sum(r['ordinary_stage_bytes_excluding_snapshots']) for r in rows)/20
    probe_mean=sum(sum(r['probe_stage_bytes']) for r in rows)/20
    protocol=read(ROOT/'protocol_draft.json');factors={r['id']:r['factors'] for r in protocol['llm_workload_rows']}
    count=lambda name:math.prod(v for k,v in factors[name].items() if k!='mean_calls')
    assert count('base_search')==960*4 and count('search_probes')==960*4
    assert count('finalist_validation')==1440 and count('finalist_probes')==480 and count('confirmatory')==7680
    size_rows=[('remaining_descriptor',14,panel_mean),('base_search_with_four_probes',960,panel_mean),
       ('searched_finalist_validation',1440,ordinary_mean),('fixed_baseline_validation',120,ordinary_mean),
       ('fresh_finalist_probes',480,probe_mean),('llm_confirmatory',7680,ordinary_mean),('fixed_llm_tuning',144,ordinary_mean)]
    sizes=[{'stage':stage,'units':units,'proxy_bytes_per_unit':rate,'primary_bytes':units*rate} for stage,units,rate in size_rows]
    prior_path=ROOT/'data/manifests/fixed_llm_tuning_resource_audit_v1.json';prior=read(prior_path)['mappo_live_size_snapshot']
    current_mappo=sum(p.stat().st_size for d in prior['runs'] for p in (ROOT/d['directory']).rglob('*') if p.is_file())
    remaining_mappo=max(0,prior['full_primary_scenario_bytes']-current_mappo)
    other_primary=sum(row['primary_bytes'] for row in sizes);reserve=20*1024**3;free=shutil.disk_usage(ROOT).free
    scenario={'schema':1,'status':'partial_observed_size_sensitivity_not_launch_admission_or_full_study_bound','recorded_utc':now,
      'analysis_sha256':sha(__file__),'operations_sha256':sha(args.operations),'operations':str(args.operations),
      'protocol_sha256':sha(ROOT/'protocol_draft.json'),'prior_mappo_resource_receipt_sha256':sha(prior_path),
      'actual_model_calls_by_analysis':0,'held_out_policy_outcomes_accessed':False,
      'means':{'candidate_bytes':panel_mean,'ordinary_episode_bytes_without_snapshots':ordinary_mean,'fresh_probe_proxy_bytes':probe_mean},
      'rows':sizes,'observed_free_bytes':free,'reserve_bytes':reserve,'mappo_current_primary_bytes_nonatomic_snapshot':current_mappo,
      'mappo_full_primary_scenario_bytes':prior['full_primary_scenario_bytes'],'mappo_remaining_primary_scenario_bytes':remaining_mappo,
      'mappo_full_compressed_backup_scenario_bytes':prior['full_compressed_backup_scenario_bytes'],
      'listed_future_primary_bytes':other_primary+remaining_mappo,
      'headroom_after_reserve_and_listed_primary_bytes':free-reserve-other_primary-remaining_mappo,
      'headroom_with_mappo_compressed_backup_and_other_full_byte_copy_scenario_bytes':free-reserve-2*other_primary-remaining_mappo-prior['full_compressed_backup_scenario_bytes'],
      'limits':['Five fixed pilot candidates do not estimate future learned-policy variation or storage tails; this is a same-size sensitivity, not a lower/upper bound.',
       'Every planned search candidate is assumed eligible; actual identity/invalid proposals can skip evaluation. Four forks are included once per search candidate.',
       'Selected-validation ordinary logs are proxied by ordinary pilot stages, without pilot snapshots; confirmatory instrumentation and future policies can differ.',
       'Fresh-probe sizes proxy the four pilot forks; declared fresh validation probes are not yet constructed or executed.',
       'MAPPO primary/backup forecasts retain the earlier measured scenario; current run-size snapshot is not atomic. Partial existing archives are conservatively not credited against its future full backup.',
       'Second scenario uses a full byte-copy allowance for listed future non-MAPPO evidence; it does not claim that such backups exist or that gzip savings are known.',
       'Excludes MAPPO/CLASSICAL deployment validation and confirmatory storage, lambda tuning, equal-time extensions, diagnostic matrices, new shared bundles, new failures, source inventories and other users filesystem growth.',
       'No data are deleted, no reserve is lowered, and no current scientific or resource rule is changed by this arithmetic.']}
    write_new(args.scenario,scenario)
    print(json.dumps({'sealed':5,'costs':operations['observed_sealed_costs'],'future_primary_gib':scenario['listed_future_primary_bytes']/1024**3,
       'free_gib':free/1024**3,'headroom_after_reserve_and_primary_gib':scenario['headroom_after_reserve_and_listed_primary_bytes']/1024**3,
       'headroom_after_backup_scenario_gib':scenario['headroom_with_mappo_compressed_backup_and_other_full_byte_copy_scenario_bytes']/1024**3}))
if __name__=='__main__': main()

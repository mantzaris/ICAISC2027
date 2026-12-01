#!/usr/bin/env python3
"""Independent pilot reconciliation and measured five-seed resource forecast."""
import gzip,hashlib,json,math,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def records(path):return [json.loads(line) for line in gzip.open(path,'rt')]
def main():
 run=ROOT/'work/mappo/20261201T110202253444Z-seed3100-e64e9ce6aeaf';manifest=json.loads((run/'manifest.json').read_text());result=json.loads((run/'result.json').read_text());storage=json.loads((ROOT/'data/manifests/mappo_storage_profile.json').read_text());dictionary=json.loads((ROOT/'data/manifests/mappo_dictionary_storage_v1.json').read_text());cfg=json.loads((ROOT/'configs/mappo_full_v5.json').read_text());checks=0
 for name,expected in manifest['source_sha256'].items():assert sha(run/'source/gprme'/name)==expected;checks+=1
 for name,key in [('config.json','config_sha256'),('genome.json','genome_sha256'),('train_mappo.py','runner_sha256')]:assert sha(run/name)==manifest[key];checks+=1
 episodes=[];updates=[];raw_sizes={name:0 for name in ('events','requests_log','network','trajectory')};raw_counts={name:0 for name in raw_sizes};ledger=episode_meta=0;curves=[];checkpoints=[]
 for segment in sorted((run/'segments').glob('segment-*')):
  curve=records(segment/'learning_curve.jsonl.gz');curves+=curve
  for row in curve:
   if row['event']=='update':updates.append(row)
   if row['event']!='episode':continue
   directory=segment/f"episode-{row['episode']:05}"
   for name,receipt in row['artifacts'].items():assert sha(directory/name)==receipt['sha256'] and (directory/name).stat().st_size==receipt['bytes'];checks+=1
   metrics=row['metrics'];assert metrics['status']=='completed' and metrics['model_requests']==0 and metrics['physics_steps']==1800 and metrics['requests_pending_at_horizon']==0;checks+=1
   streams={name:records(directory/(name+'.jsonl.gz')) for name in raw_sizes}
   for name,values in streams.items():raw_sizes[name]+=(directory/(name+'.jsonl.gz')).stat().st_size;raw_counts[name]+=len(values)
   attempted={x['request_id'] for x in streams['events'] if x['kind']=='request_attempted'};logged={x['request_id'] for x in streams['requests_log']};assert attempted==logged and len(attempted)==row['decisions'];checks+=1
   terminal=[x for x in streams['requests_log'] if x.get('terminal_or_inactive_agent') and x.get('executed') is False];assert not terminal
   episodes.append({'episode':row['episode'],'world_seed':row['world_seed'],'regime':row['regime'],'decisions':row['decisions'],'terminal_only_mask_affected_rows':len(terminal),'completion':metrics['completion'],'cpu_seconds':row['cpu_seconds'],'wall_seconds':row['wall_seconds'],'critic':row['critic']})
   ledger+=(directory/'credits.jsonl').stat().st_size;episode_meta+=sum(p.stat().st_size for p in directory.iterdir() if p.suffix=='.json')
  for p in segment.glob('checkpoint-*.pt.gz.json'):
   r=json.loads(p.read_text());body=Path(str(p)[:-5]);assert sha(body)==r['sha256'] and r['contract']==manifest['training_contract'];checks+=1;checkpoints.append((body,r))
 assert sum(x['decisions'] for x in episodes)==result['actor_decisions']==2641
 assert sum(x['cpu_seconds'] for x in episodes+updates)==result['training_cpu_seconds'];assert abs(sum(x['wall_seconds'] for x in episodes+updates)-result['training_wall_seconds'])<1e-8;checks+=3
 first=next((p,r) for p,r in checkpoints if r['pending_decisions']);last=next((p,r) for p,r in checkpoints if not r['pending_decisions']);start=json.loads((run/'segments/segment-0001/start.json').read_text());assert (ROOT/Path(start['resumed_checkpoint'])).resolve()==first[0].resolve() and start['start_progress']==first[1]['progress'];checks+=1
 bank=json.loads((ROOT/'configs/development_banks.json').read_text())['suites']['TRAIN'];assert [(r['seed'],r['regime'],r['bodies'],r['horizon']) for r in bank]==[(seed,cfg['regimes'][i%4],cfg['bodies'],cfg['episode_seconds']) for i,seed in enumerate(cfg['training_world_seeds'])];checks+=1
 factor=5*1112/2;full_decisions=result['actor_decisions']*factor;normal_checkpoint_count=5*(556//10+1);dict_by_name={r['stream']:r for r in dictionary['rows']}
 projection={}
 for mode in ['gzip_members','dictionary_frames']:
  raw={name:raw_sizes[name]*factor*(dict_by_name[name][mode]['bytes']/dict_by_name[name]['gzip_members']['bytes']) for name in raw_sizes}
  receipt_row=dict_by_name['training_decisions'];receipt_bytes=full_decisions*receipt_row[mode]['bytes']/receipt_row['validation_records']
  source=sum(p.stat().st_size for p in (run/'source').rglob('*') if p.is_file())*5
  dictionary_bytes=sum(p.stat().st_size for p in (ROOT/'data/dictionaries/mappo_v1').glob('*.bin'))*5 if mode=='dictionary_frames' else 0
  # Metadata is small but kept separately from source and episode raw data.
  curve_bytes=sum(len(gzip.compress((json.dumps(row,sort_keys=True)+'\n').encode(),compresslevel=6,mtime=0)) for row in curves if row['event'] in ('episode','update'))*factor
  checkpoint_metadata=last[0].with_name(last[0].name+'.json').stat().st_size*normal_checkpoint_count
  categories={'raw_streams':sum(raw.values()),'raw_stream_breakdown':raw,'training_decision_receipts':receipt_bytes,'ledger_journals':ledger*factor,'episode_metadata':episode_meta*factor,'learning_curves':curve_bytes,'completed_update_checkpoints':last[0].stat().st_size*normal_checkpoint_count,'checkpoint_metadata':checkpoint_metadata,'source_snapshots':source,'shared_dictionary_copies':dictionary_bytes,'fixed_run_metadata_allowance':5*65536,'automatic_pending_rollout_checkpoints':0}
  total=sum(v for v in categories.values() if not isinstance(v,dict))
  projection[mode]={'categories_bytes':{k:({n:math.ceil(vv) for n,vv in v.items()} if isinstance(v,dict) else math.ceil(v)) for k,v in categories.items()},'primary_bytes':math.ceil(total),'primary_gib':total/2**30,'primary_plus_full_byte_copy_backup_bytes':math.ceil(2*total),'primary_plus_full_byte_copy_backup_gib':2*total/2**30,'controlled_stop_pending_checkpoint_measured_bytes_each':first[0].stat().st_size,'normal_checkpoint_count':normal_checkpoint_count}
 # CPU/wall observations include current gzipped raw. Adjust only measured raw
 # encoder differences and add the newly declared complete training receipts.
 costs={}
 for mode in ['gzip_members','dictionary_frames']:
  cost={}
  for metric,base in [('cpu_seconds',result['training_cpu_seconds']),('wall_seconds',result['training_wall_seconds'])]:
   delta=sum((dict_by_name[name][mode][metric]-dict_by_name[name]['gzip_members'][metric])/dict_by_name[name]['validation_records']*raw_counts[name]*factor for name in raw_sizes)
   receipts=dict_by_name['training_decisions'][mode][metric]/dict_by_name['training_decisions']['validation_records']*full_decisions
   seconds=base*factor+delta+receipts;cost[metric]=seconds;cost[metric.replace('_seconds','_hours')]=seconds/3600
  cost['three_worker_perfect_packing_lower_bound_hours']=[cost['cpu_hours']/3,cost['wall_hours']/3];cost['three_worker_five_whole_seed_two_wave_hours']=[2*cost['cpu_hours']/5,2*cost['wall_hours']/5];costs[mode]=cost
 free=shutil.disk_usage(ROOT).free
 report={'status':'pilot_independently_reconciled_resource_forecast_not_launch_approval','checks':checks,'pilot_directory':str(run.relative_to(ROOT)),'pilot_manifest_sha256':sha(run/'manifest.json'),'pilot_result_sha256':sha(run/'result.json'),'source_digest':manifest['source_digest'],'storage_profile_sha256':sha(ROOT/'data/manifests/mappo_storage_profile.json'),'dictionary_validation_sha256':sha(ROOT/'data/manifests/mappo_dictionary_storage_v1.json'),'audit_script_sha256':sha(__file__),'episodes':episodes,'actual_joint_transitions':3600,'actual_updates':1,'actual_actor_decisions':2641,'resume_pending_decisions':first[1]['pending_decisions'],'terminal_only_rows_affected':0,'common_train_bank_sha256':sha(ROOT/'configs/development_banks.json'),'forecast_full_seeds':5,'complete_episodes_per_seed':1112,'actual_joint_transitions_per_seed':2001600,'total_joint_transitions':10008000,'checkpoint_strategy':'Every10completed PPOupdates plus final:56perseed/280total; pending rollout checkpoints only on explicit controlled stop; no evidence deletion.','storage_projection':projection,'cost_projection':costs,'peak_single_worker_rss_bytes':max(json.loads(p.read_text())['peak_process_rss_bytes'] for p in (run/'segments').glob('*/result.json')),'free_filesystem_bytes_at_audit':free,'full_training_started':False,'planned_max_concurrent_workers':3,'full_configuration_sha256':sha(ROOT/'configs/mappo_full_v5.json'),'limits':['Rates measured on only2initial episodes and1update; evolving policies/regimes can change decisions, runtime and storage.','Dictionary byte ratios measured on separate episode1; receipt dictionary validation uses second half of existing episode0sample.','Wall-time projection uses current host contention; three-worker/two-wave division is not a throughput measurement.','Core cost projection excludes sparse checkpoint serialization and one-time startup; both measured pilot segments including startup/checkpoints are separately retained.','Full byte-copy backup is a conservative explicit second-copy allowance, not a claim of off-device backup.','No full run may start until root resource gate and CPU/memory ceilings are cleared.']}
 (ROOT/'data/manifests/mappo_performance_audit_forecast.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'checks':checks,'storage':projection,'costs':costs,'free_gib':free/2**30},indent=2))
if __name__=='__main__':main()

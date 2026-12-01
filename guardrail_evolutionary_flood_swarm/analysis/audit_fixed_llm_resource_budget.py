#!/usr/bin/env python3
"""Read-only measurements supporting a prospective tuning resource allocation.

No model call, world construction, outcome selection, or evidence deletion.
Only closed timing streams and MAPPO episode file sizes are inspected.
"""
from pathlib import Path
import argparse, datetime, gzip, hashlib, json, shutil, statistics
ROOT=Path(__file__).resolve().parents[1]
GIB=1024**3

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def compact(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    config=ROOT/'configs/fixed_llm_tuning_v1.json'
    reserve=ROOT/'configs/development_request_reserve_v1.json'
    base=ROOT/'work/timing_validation_v1/20261201T122920012562Z'
    analysis=base/'analysis.json';old_forecast=ROOT/'data/manifests/mappo_performance_audit_forecast.json'
    c=json.loads(config.read_text());a=json.loads(analysis.read_text());r=json.loads(reserve.read_text())
    assert c['episode_count']==144 and c['maximum_runtime_calls']==13824
    allocation=next(x for x in r['allocations'] if x['id']=='fixed_llm_tuning_v1')
    assert allocation['requests']==13824 and r['unallocated_reserve_requests']==113648
    wall=[x for x in a['cases'] if x['mode']=='wall_clock'];assert len(wall)==12
    rows=[]
    streams={'raw':'model_raw.stream.jsonl','lifecycle':'model_lifecycle.stream.jsonl',
        'events':'events.stream.jsonl','requests':'completions.stream.jsonl',
        'trajectory':'trajectories.stream.jsonl','network':'network.stream.jsonl','telemetry':'telemetry.stream.jsonl'}
    for directory in sorted(base.glob('*wall_clock')):
        sizes={};counts={};hashes={}
        for key,name in streams.items():
            path=directory/name;lines=path.read_bytes().splitlines(keepends=True)
            assert all(line.endswith(b'\n') for line in lines)
            sizes[key]=sum(len(gzip.compress(line,compresslevel=6,mtime=0)) for line in lines)
            counts[key]=len(lines);hashes[name]=sha(path)
        raw=[json.loads(line) for line in (directory/streams['raw']).read_text().splitlines()]
        # Dispatch stores context; completion stores raw response and request
        # contract (which includes its context); allowance covers three envelopes,
        # hash chain, collection receipt and formatting. This is a size scenario,
        # not fabricated completion-journal evidence or an exact upper bound.
        journal=sum(len(compact(x['context']))+len(compact(x.get('request_contract')))
            +len(compact(x['response']['choices'][0]['message']['content']))+4096 for x in raw)
        ledger=(directory/'credits.jsonl').stat().st_size;hashes['credits.jsonl']=sha(directory/'credits.jsonl')
        overhead=512*1024
        total=sum(sizes.values())+journal+ledger+overhead
        rows.append({'directory':str(directory.relative_to(ROOT)),'stream_hashes':hashes,
            'gzip_member_bytes':sizes,'record_counts':counts,'journal_scenario_bytes':journal,
            'ledger_bytes':ledger,'metadata_and_prefix_allowance_bytes':overhead,'episode_scenario_bytes':total})
    mean=statistics.mean(x['episode_scenario_bytes'] for x in rows)
    # Half the candidates use maximum retrieval. A threefold increase in their
    # raw/lifecycle/journal sizes is deliberately a scenario, not a proven bound.
    large=statistics.mean(x['gzip_member_bytes']['raw']+x['gzip_member_bytes']['lifecycle']+x['journal_scenario_bytes'] for x in rows)
    source_allowance=4*1024**2
    episode_bytes=[];mappo=[];archive_samples=[];current=0
    for directory in sorted((ROOT/'work/mappo').glob('20261201T1204*')):
        if not (directory/'manifest.json').exists():continue
        files=[p for p in directory.rglob('*') if p.is_file()]
        observed=sum(p.stat().st_size for p in files);current+=observed
        closed=sorted(directory.glob('segments/*/episode-*/metrics.json'))
        sizes=[sum(p.stat().st_size for p in m.parent.iterdir() if p.is_file()) for m in closed]
        episode_bytes.extend(sizes)
        mappo.append({'directory':str(directory.relative_to(ROOT)),'closed_episodes':len(closed),
            'observed_bytes_including_active_files':observed,'mean_closed_episode_bytes':statistics.mean(sizes),
            'closed_metric_paths':[str(m.relative_to(ROOT)) for m in closed]})
        for i in sorted({0,len(closed)//2,len(closed)-1}):
            ep=closed[i].parent;files=sorted(p for p in ep.iterdir() if p.is_file())
            before={p.name:sha(p) for p in files}
            raw=sum(p.stat().st_size for p in files)
            compressed=sum(len(gzip.compress(p.read_bytes(),compresslevel=6,mtime=0))+1024 for p in files)
            assert before=={p.name:sha(p) for p in files},'closed MAPPO input changed'
            archive_samples.append({'directory':str(ep.relative_to(ROOT)),'file_sha256':before,
                'source_bytes':raw,'independent_file_gzip_plus_tar_allowance_bytes':compressed})
    old=json.loads(old_forecast.read_text())['storage_projection']['dictionary_frames']
    cats=old['categories_bytes'];fixed=sum(cats[k] for k in ('completed_update_checkpoints','checkpoint_metadata',
        'source_snapshots','shared_dictionary_copies','fixed_run_metadata_allowance','learning_curves'))
    mappo_total=statistics.mean(episode_bytes)*5560+fixed
    mappo_remaining=max(old['primary_bytes'],mappo_total)-current
    archive_ratio=sum(x['independent_file_gzip_plus_tar_allowance_bytes'] for x in archive_samples)/sum(x['source_bytes'] for x in archive_samples)
    archive_scenario=statistics.mean(episode_bytes)*5560*archive_ratio+fixed
    free=shutil.disk_usage(ROOT).free;headroom=free-20*GIB
    pins=[config,reserve,analysis,old_forecast,ROOT/'src/gprme/fixed_llm_tuning.py',ROOT/'src/gprme/compressed_evidence.py',ROOT/'src/gprme/inference_journal.py']
    result={'schema':1,'status':'prospective_resource_audit_not_launch_or_completion_evidence','started_utc':started,
        'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'analysis_sha256':sha(__file__),
        'input_sha256':{str(p.relative_to(ROOT)):sha(p) for p in pins},'actual_model_calls_by_analysis':0,
        'allocation':allocation,'complete_grid_episodes':144,'maximum_prompt_tokens':13824*3904,'maximum_output_tokens':13824*192,
        'measured_wall_reference':{'episodes':12,'physical_calls':sum(x['requests'] for x in wall),
            'gpu_seconds':sum(x['allocated_gpu_seconds'] for x in wall),
            'gpu_seconds_min':min(x['allocated_gpu_seconds'] for x in wall),'gpu_seconds_max':max(x['allocated_gpu_seconds'] for x in wall),
            'prompt_tokens':sum(x['prompt_tokens'] for x in wall),'output_tokens':sum(x['completion_tokens'] for x in wall),
            'projection_144_episode_gpu_hours':sum(x['allocated_gpu_seconds'] for x in wall)*12/3600},
        'gpu_recommendation':{'admission_cap_seconds':144*c['episode_reservation_seconds'],'admission_cap_hours':144*c['episode_reservation_seconds']/3600,
            'episode_reservation_seconds':c['episode_reservation_seconds'],'hard_runtime_timeout':False,
            'scope':'Admission only; admitted calls drain. HTTP timeout excludes worker-pool wait. Setup/server idle excluded from episode allocation and retained separately. No winner from partial grid.'},
        'tuning_storage':{'per_episode':rows,'shared_source_and_declaration_allowance_bytes':source_allowance,
            'same_size_144_mean_bytes':mean*144+source_allowance,'same_size_144_observed_max_bytes':max(x['episode_scenario_bytes'] for x in rows)*144+source_allowance,
            'half_max_retrieval_3x_sensitive_stream_scenario_bytes':(mean+large)*144+source_allowance,
            'recommended_primary_allowance_bytes':GIB,'recommended_backup_allowance_bytes':GIB,
            'recommendation_is_hard_bound':False,'storage_method':'All records retained; independent level6 gzip members, uncompressed ledger/inference journals. No rewrite or deletion of existing evidence.'},
        'mappo_live_size_snapshot':{'runs':mappo,'current_bytes':current,'closed_episode_count':len(episode_bytes),
            'mean_closed_episode_bytes':statistics.mean(episode_bytes),'full_primary_scenario_bytes':mappo_total,
            'remaining_primary_scenario_bytes':mappo_remaining,'archive_samples':archive_samples,
            'sample_compressed_ratio':archive_ratio,'full_compressed_backup_scenario_bytes':archive_scenario,
            'prior_full_byte_copy_backup_bytes':old['primary_bytes']},
        'disk':{'observed_free_bytes':free,'minimum_free_reserve_bytes':20*GIB,'headroom_above_reserve_bytes':headroom,
            'after_remaining_mappo_primary_and_2GiB_tuning_headroom_bytes':headroom-mappo_remaining-2*GIB,
            'after_those_and_full_compressed_mappo_backup_scenario_bytes':headroom-mappo_remaining-2*GIB-archive_scenario,
            'after_those_and_full_byte_copy_mappo_backup_bytes':headroom-mappo_remaining-2*GIB-old['primary_bytes'],
            'descriptor_storage_not_subtracted':True,'combined_full_study_storage_gate_passed':False},
        'limits':['The12wall cases use original8/8/4 retrieval and current v4 policy; other prompts and24/24/8 may change traffic, queueing and compression.',
            'Threefold sensitive-stream expansion is a planning scenario, not a record-size guarantee; token limits do not directly bound dynamic JSON schema bytes.',
            'MAPPO is active: current directory bytes are a non-atomic size snapshot. Only completed episode bytes enter rates, and nine closed sample sets were hash-stable.',
            'All future policy-dependent storage rates remain estimates; current measured MAPPO rates closely match the prior2episode forecast.',
            'Compressed backup scenario uses independent per-file gzip plus1024bytes/file for tar headers on first/middle/latest closed episodes of each running seed; it is not an already-created full backup.',
            'Full-byte-copy MAPPO backup does not fit with the20GiB reserve and tuning allowance; a verified lossless archive may fit but descriptor consumption must be settled first.',
            'All backups described here are same-filesystem copies, not off-device disaster protection.',
            'No full study storage feasibility, baseline adequacy, selected fixed prompt, or completion date is established. Recheck disk after descriptor stage before tuning.']}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps({'output':str(args.output),'timing_hours':result['measured_wall_reference']['projection_144_episode_gpu_hours'],
        'tuning_gib':{k:v/GIB for k,v in result['tuning_storage'].items() if k.endswith('_bytes') and isinstance(v,(int,float))},
        'disk_gib':{k:v/GIB for k,v in result['disk'].items() if k.endswith('_bytes')}},indent=2))
if __name__=='__main__':main()

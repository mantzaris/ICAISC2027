#!/usr/bin/env python3
import cProfile,hashlib,importlib.util,json,os,pstats,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
 cfg=json.loads((ROOT/'configs/mappo_profile_v3.json').read_text());out=ROOT/'work/mappo_profile_v3';out.mkdir(exist_ok=False)
 spec=importlib.util.spec_from_file_location('capture',ROOT/'src/gprme/source_bundle.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);sources=helper.capture_source(ROOT,out/'source');sys.path.insert(0,str(out/'source'))
 import numpy as np,torch
 from transformers import AutoTokenizer
 from gprme.engine import Engine
 from gprme.world import development_world
 from gprme.serving import FixtureBackend
 from gprme.controllers import ClassicalController
 from gprme.mappo import encode_context
 from gprme.prompting import RuntimePromptCounter
 torch.set_num_threads(1);genome=json.loads((ROOT/'configs/mappo_genome_v3.json').read_text());meta=json.loads((ROOT/'data/manifests/local_model.json').read_text())
 tokenizer=AutoTokenizer.from_pretrained(meta['local_path'],revision=meta['tokenizer_revision'],local_files_only=True);counter=RuntimePromptCounter(tokenizer,genome,meta['tokenizer_revision']);actor=ClassicalController();engine=Engine(development_world(cfg['seed'],cfg['bodies'],'healthy'),FixtureBackend(actor.decide),genome=genome,context_token_counter=counter)
 engine.advance_until(cfg['state_after_simulation_seconds']);rows=[];new=None
 try:
  for mode in cfg['modes']:
   cached=None
   def central():
    nonlocal cached
    if mode=='prebudget_cached_tick' and cached is not None:return cached
    vectors=np.stack([encode_context(engine.actor_context(a,apply_budget=(mode=='budgeted_per_call'))) for a in engine.agents.values() if a.alive]);result=np.concatenate((vectors.mean(0),vectors.max(0)))
    if mode=='prebudget_cached_tick':cached=result
    return result
   before=counter.calls;start=time.perf_counter();cpu=time.process_time();profile=cProfile.Profile();profile.enable()
   for _ in range(cfg['repetitions_per_mode']):value=central()
   profile.disable();elapsed=time.perf_counter()-start;cpu=time.process_time()-cpu
   if mode=='prebudget_per_call':new=value.copy()
   if mode=='prebudget_cached_tick':assert np.array_equal(new,value)
   path=out/(mode+'.prof');profile.dump_stats(path);stats=pstats.Stats(profile);top=sorted(stats.stats.items(),key=lambda item:item[1][3],reverse=True)[:18]
   rows.append({'mode':mode,'wall_seconds':elapsed,'cpu_seconds':cpu,'counter_calls':counter.calls-before,'pooled_sha256':hashlib.sha256(value.tobytes()).hexdigest(),'profile_sha256':sha(path),'top_cumulative':[{'file':key[0],'line':key[1],'function':key[2],'primitive_calls':v[0],'calls':v[1],'total_seconds':v[2],'cumulative_seconds':v[3]} for key,v in top]})
 finally:engine.close()
 report={'status':'executed_same_state_critic_microprofile','source_sha256':sources,'source_snapshot':str((out/'source').relative_to(ROOT)),'config_sha256':sha(ROOT/'configs/mappo_profile_v3.json'),'script_sha256':sha(Path(__file__)),'counter_contract':counter.contract_id,'rows':rows,'heldout_access':False,'model_calls':0,'gpu_work':False,'limits':['Same fixed actual private state and32repeated calls per mode; not an end-to-end training-speed estimate.','Prebudget critic is a declared training-only amendment; equality with budgeted critic is not assumed.','Prebudget cached output verified bit-identical to uncached prebudget pool for this fixed phase.']}
 (ROOT/'data/manifests/mappo_profile_v3.json').write_text(json.dumps(report,indent=2)+'\n');print([(r['mode'],r['wall_seconds'],r['counter_calls']) for r in rows],flush=True)
if __name__=='__main__':main()

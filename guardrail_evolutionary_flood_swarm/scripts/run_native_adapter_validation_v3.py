#!/usr/bin/env python3
"""One-worker, immutable-source native validation and matched policy transfer."""
import hashlib,importlib.util,json,math,os,shutil,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',PYTHONDONTWRITEBYTECODE='1')
    sys.dont_write_bytecode=True
    cfgpath=ROOT/'configs/native_adapter_validation_v3.json';cfg=json.loads(cfgpath.read_text());stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=ROOT/'work/fidelity'/('native-adapter-validation-v3-'+stamp);out.mkdir()
    shutil.copyfile(cfgpath,out/'contract.json');shutil.copyfile(__file__,out/'runner.py')
    spec=importlib.util.spec_from_file_location('_capture_native',ROOT/'src/gprme/source_bundle.py');capture=importlib.util.module_from_spec(spec);spec.loader.exec_module(capture)
    sources=capture.capture_source(ROOT,out/'source');workers=out/'workers';workers.mkdir()
    external={}
    for name in ['gazebo_world_worker_v3.py','run_gazebo_primitives.py']:
        path=ROOT/'scripts'/name;shutil.copyfile(path,workers/name);external[name]=sha(workers/name)
        if sha(path)!=external[name]:raise RuntimeError('external source changed during capture')
    for path,name,expected in [(ROOT/cfg['genome'],'genome.json',cfg['genome_sha256']),(ROOT/'data/manifests/local_model.json','local_model.json',cfg['local_model_manifest_sha256'])]:
        if sha(path)!=expected:raise RuntimeError('registered input drift')
        shutil.copyfile(path,out/name)
    manifest={'schema':1,'status':'captured_before_execution','utc':stamp,'config_sha256':sha(out/'contract.json'),
              'runner_sha256':sha(out/'runner.py'),'source_sha256':sources,'external_sha256':external,'path':str(out.relative_to(ROOT))}
    (out/'start.json').write_text(json.dumps(manifest,indent=2)+'\n')
    sys.path.insert(0,str(out/'source'))
    import torch,gprme
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    if Path(gprme.__file__).resolve().parent!=(out/'source/gprme').resolve():raise RuntimeError('nonfrozen package imported')
    from gprme.world import World,Body,development_world
    from gprme.fidelity_vmas_v3 import MotorBoundedVmasWorld
    from gprme.fidelity_gazebo_v3 import CalibratedGazeboWorld
    from gprme.engine import Engine
    from gprme.controllers import ClassicalController
    from gprme.serving import FixtureBackend
    from gprme.compressed_evidence import CompressedDurableRecords
    from gprme.prompting import RuntimePromptCounter
    from gprme.schema import compile_genome
    from transformers import AutoTokenizer
    model=json.loads((out/'local_model.json').read_text());genome=compile_genome(json.loads((out/'genome.json').read_text()))
    for item in model['files']:
        if item['file'] in ['tokenizer.json','tokenizer_config.json','vocab.json','merges.txt','config.json']:
            if sha(Path(model['local_path'])/item['file'])!=item['sha256']:raise RuntimeError('tokenizer bytes differ')
    tokenizer=AutoTokenizer.from_pretrained(model['local_path'],revision=model['tokenizer_revision'],local_files_only=True)
    counter=RuntimePromptCounter(tokenizer,genome,model['tokenizer_revision'])
    def adapt(base,kind):
        if kind=='motor_bounded_vmas_v3':return MotorBoundedVmasWorld.from_world(base)
        if kind=='calibrated_gazebo_v3':return CalibratedGazeboWorld.from_world(base,worker_path=workers/'gazebo_world_worker_v3.py')
        return base
    def state(world,now):
        return {'time':now,'bodies':{b.id:{'position':[b.x,b.y],'heading':b.heading,'speed':b.speed,'energy':b.energy,'alive':b.alive} for b in world.bodies},
                'native_states':getattr(world,'native_states',None),'motor_audit':getattr(world,'native_force_audit',None),
                'native_microstates':getattr(world,'native_microstates',None)}
    def penetration(world):
        bodies=[b for b in world.bodies if b.alive];maximum=0.
        for i,b in enumerate(bodies):
            for other in bodies[i+1:]:maximum=max(maximum,.5-math.dist((b.x,b.y),(other.x,other.y)))
            for x0,y0,x1,y1 in world.obstacles:
                distance=math.hypot(b.x-max(x0,min(x1,b.x)),b.y-max(y0,min(y1,b.y)));maximum=max(maximum,.25-distance)
        return maximum
    def artifacts(path,world):
        native={}
        if getattr(world,'native_run_path',None):native={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/world.native_run_path).iterdir() if p.is_file()}
        return {'artifact_sha256':{p.name:sha(p) for p in path.iterdir() if p.is_file()},'native_artifact_sha256':native}
    validation=[];episodes=[];started=time.monotonic();cpu=time.process_time()
    for kind in cfg['engines']:
        for case in cfg['validation_cases']:
            directory=out/'validation'/kind/case['name'];directory.mkdir(parents=True)
            kwargs={} if case['obstacles'] else {'obstacles':()}
            base=World(1,[Body('h0',*case['start'],heading=case['heading'],target=tuple(case['target']))],[],horizon=case['seconds'],**kwargs)
            world=adapt(base,kind);identity=world.backend_identity() if hasattr(world,'backend_identity') else {'engine':'cpu_reference_v1'}
            trace=CompressedDurableRecords(directory/'physics_ticks.jsonl.gz');maxpenetration=0.;maxmotor=0.;began=time.monotonic()
            try:
                for tick in range(round(case['seconds']/world.dt)):
                    world.physics();trace.append(state(world,(tick+1)*world.dt));maxpenetration=max(maxpenetration,penetration(world))
                    if kind=='motor_bounded_vmas_v3':maxmotor=max(maxmotor,max(r['maximum_motor_acceleration'] for r in world.native_force_audit['hosts'].values()))
            finally:
                trace.close()
                if hasattr(world,'close'):world.close()
            distance=math.dist((world.bodies[0].x,world.bodies[0].y),case['target'])
            passed=distance<=cfg['validation_tolerances']['final_goal_distance_m'] and maxpenetration<=cfg['validation_tolerances']['pair_or_obstacle_penetration_m']
            if kind=='motor_bounded_vmas_v3':passed &= maxmotor<=cfg['validation_tolerances']['vmas_commanded_motor_acceleration_m_per_s2']
            row={'engine':kind,'case':case['name'],'path':str(directory.relative_to(ROOT)),'backend_identity':identity,'passed':passed,'final_goal_error_m':distance,'maximum_endpoint_penetration_m':maxpenetration,'maximum_motor_acceleration':maxmotor if kind=='motor_bounded_vmas_v3' else None,'wall_seconds':time.monotonic()-began,**artifacts(directory,world)}
            validation.append(row);print(json.dumps({'validation':case['name'],'engine':kind,'passed':passed,'goal_error_m':distance}),flush=True)
        for seed in cfg['transfer_seeds']:
            directory=out/'episodes'/kind/str(seed);directory.mkdir(parents=True)
            base=development_world(seed,cfg['bodies'],cfg['condition']);base.horizon=cfg['horizon'];world=adapt(base,kind)
            identity=world.backend_identity() if hasattr(world,'backend_identity') else {'engine':'cpu_reference_v1'}
            actor=ClassicalController();backend=FixtureBackend(actor.decide);backend.name='CLASSICAL_NATIVE_V3_DEVELOPMENT'
            engine=Engine(world,backend,genome=genome,journal=directory/'credits.jsonl',context_token_counter=counter)
            streams=[]
            for name in ['events','requests_log','trajectory']:
                stream=CompressedDurableRecords(directory/(name+'.jsonl.gz'),getattr(engine,name));setattr(engine,name,stream);streams.append(stream)
            network=CompressedDurableRecords(directory/'network.jsonl.gz',engine.network.events);engine.network.events=network;streams.append(network)
            physics=CompressedDurableRecords(directory/'physics_ticks.jsonl.gz');streams.append(physics)
            initial={b.id:[b.x,b.y] for b in world.bodies};previous=initial.copy();travel=0.;maxpenetration=0.;maxmotor=0.;maxrequested=0.;maxcontact=0.;began=time.monotonic()
            try:
                while engine.now<world.horizon-1e-9:
                    engine.advance_until(min(world.horizon,(engine.tick_index+1)*world.dt));physics.append(state(world,engine.now))
                    for b in world.bodies:travel+=math.dist(previous[b.id],(b.x,b.y));previous[b.id]=[b.x,b.y]
                    maxpenetration=max(maxpenetration,penetration(world))
                    if kind=='motor_bounded_vmas_v3':
                        for a in world.native_force_audit['hosts'].values():
                            maxmotor=max(maxmotor,a['maximum_motor_acceleration']);maxrequested=max(maxrequested,a['maximum_requested_motor_acceleration']);maxcontact=max(maxcontact,a['maximum_native_contact_force'])
                metrics=engine.run();metrics['wall_seconds']=time.monotonic()-began
            finally:
                engine.close()
                for stream in streams:stream.close()
                if hasattr(world,'close'):world.close()
            if metrics['engine']!=identity['engine']:raise RuntimeError('native identity differs')
            (directory/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
            row={'engine':kind,'seed':seed,'path':str(directory.relative_to(ROOT)),'initial_positions':initial,'metrics':metrics,'backend_identity':identity,'0.1s_trajectory_chord_sum_m':travel,'maximum_endpoint_penetration_m':maxpenetration,'maximum_motor_acceleration':maxmotor if kind=='motor_bounded_vmas_v3' else None,'maximum_requested_motor_acceleration':maxrequested if kind=='motor_bounded_vmas_v3' else None,'maximum_contact_force':maxcontact if kind=='motor_bounded_vmas_v3' else None,**artifacts(directory,world)}
            episodes.append(row);print(json.dumps({'episode':seed,'engine':kind,'valid_tasks':metrics['valid_tasks'],'motor_acceleration':row['maximum_motor_acceleration']}),flush=True)
    report={**manifest,'status':'completed_separate_development_validation_and_transfer','validation':validation,'episodes':episodes,'context_counter_contract_id':counter.contract_id,'cpu_seconds_main_process':time.process_time()-cpu,'wall_seconds':time.monotonic()-started,'native_subprocess_cpu_seconds':None,'all_validation_passed':all(r['passed'] for r in validation),'full_fidelity_gate_passed':False,'heldout_events_loaded':False,'model_calls':0,'gpu_work':False,'limits':cfg['limits']+['Main-process CPU excludes Gazebo subprocess CPU, which was not separately metered.']}
    for name,expected in sources.items():
        if sha(out/'source/gprme'/name)!=expected:raise RuntimeError('immutable source changed')
    for name,expected in external.items():
        if sha(workers/name)!=expected:raise RuntimeError('immutable worker changed')
    target=ROOT/'data/manifests/native_adapter_validation_v3.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':str(target.relative_to(ROOT)),'all_validation_passed':report['all_validation_passed']}),flush=True)
if __name__=='__main__':main()

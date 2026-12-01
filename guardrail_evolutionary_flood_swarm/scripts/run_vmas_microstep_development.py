#!/usr/bin/env python3
"""Finite, predeclared VMAS microstep calibration with all native forces retained."""
import hashlib, importlib.util, json, math, os, shutil, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def command(name, now):
    if name == 'in_place_turn_2s': return 0., .5
    if name == 'curved_drive_4s': return .5, .5
    if name == 'bounded_acceleration_braking_6s':
        midpoint = now + .05
        return min(.5, .25 * midpoint, .25 * (6 - midpoint)), 0.
    if name == 'decision_delay_2s_then_drive_2s': return (0. if now < 2 else .5), 0.
    return .5, 0.

def make_world(m, microsteps, force, pair, wall):
    world = m.World(batch_dim=1, device=m.torch.device('cpu'), dt=.1 / microsteps,
                    drag=0., linear_friction=0., angular_friction=0., substeps=1,
                    collision_force=force)
    for index in range(2 if pair else 1):
        agent = m.Agent(name=f'body{index}', shape=m.Sphere(radius=.25), collide=True,
                        rotatable=True, u_range=[.5, 1.], dynamics=m.DiffDrive(world, integration='rk4'))
        world.add_agent(agent)
        agent.set_pos(m.torch.tensor([(-1. if pair else 0.) if index == 0 else 1., 0.]), batch_index=None)
        agent.set_rot(m.torch.tensor([0. if index == 0 else math.pi]), batch_index=None)
        agent.set_vel(m.torch.zeros(2), batch_index=None)
        agent.set_ang_vel(m.torch.zeros(1), batch_index=None)
    if wall:
        obstacle = m.Landmark(name='wall', shape=m.Box(length=.2, width=4.), collide=True, movable=False)
        world.add_landmark(obstacle)
        obstacle.set_pos(m.torch.tensor([2.1, 0.]), batch_index=None)
        obstacle.set_rot(m.torch.zeros(1), batch_index=None)
    return world

def run_case(m, name, n, force, path, tolerances):
    seconds = {'straight_5s':5, 'in_place_turn_2s':2, 'curved_drive_4s':4,
               'bounded_acceleration_braking_6s':6, 'decision_delay_2s_then_drive_2s':4,
               'wall_contact_6s':6, 'two_body_contact_5s':5}[name]
    pair, wall = name == 'two_body_contact_5s', name == 'wall_contact_6s'
    world = make_world(m, n, force, pair, wall)
    penetration = 0.; prerelease = 0.; peak_force = 0.; peak_torque = 0.; peak_contact = 0.; excessive = 0; steps = 0
    with path.open('x') as stream:
        for tick in range(round(seconds / .1)):
            linear, angular = command(name, tick * .1)
            for micro in range(n):
                applied = {}
                for agent in world.agents:
                    agent.action.u = m.torch.tensor([[linear, angular]], dtype=m.torch.float32)
                    agent.dynamics.process_action()
                    applied[agent.name] = (agent.state.force[0].tolist(), float(agent.state.torque[0, 0]))
                world.step(); steps += 1
                bodies = []
                for agent in world.agents:
                    actuator, torque = applied[agent.name]
                    total = world.forces_dict[agent][0].tolist()
                    contact = [total[i] - actuator[i] for i in range(2)]
                    acceleration = math.hypot(*actuator) / agent.mass
                    peak_force = max(peak_force, math.hypot(*actuator)); peak_torque = max(peak_torque, abs(torque))
                    peak_contact = max(peak_contact, math.hypot(*contact)); excessive += acceleration > .250001
                    bodies.append({'position':agent.state.pos[0].tolist(), 'heading':float(agent.state.rot[0, 0]),
                                   'velocity':agent.state.vel[0].tolist(), 'angular_velocity':float(agent.state.ang_vel[0, 0]),
                                   'mass':agent.mass, 'actuator_force':actuator, 'actuator_torque':torque,
                                   'total_native_force':total, 'contact_force':contact,
                                   'actuator_acceleration_norm':acceleration})
                if pair: penetration = max(penetration, .5 - math.dist(*[b['position'] for b in bodies]))
                if wall: penetration = max(penetration, bodies[0]['position'][0] + .25 - 2.)
                now = steps * .1 / n
                if name == 'decision_delay_2s_then_drive_2s' and now <= 2. + 1e-10:
                    prerelease = max(prerelease, math.hypot(*bodies[0]['position']))
                stream.write(json.dumps({'time':now, 'outer_tick':tick, 'microstep':micro,
                                         'command':[linear, angular], 'bodies':bodies}, separators=(',', ':')) + '\n')
            stream.flush(); os.fsync(stream.fileno())
    expected = {'straight_5s':(2.5, 0, 0), 'in_place_turn_2s':(0, 0, 1.),
                'curved_drive_4s':(math.sin(2), 1-math.cos(2), 2.),
                'bounded_acceleration_braking_6s':(2., 0, 0), 'decision_delay_2s_then_drive_2s':(1., 0, 0)}.get(name)
    row = {'case':name, 'native_steps':steps, 'native_seconds':steps * world.dt,
           'endpoint':bodies[0], 'expected_analytic_endpoint':expected, 'passed':True,
           'force_audit':{'maximum_actuator_force_N':peak_force, 'maximum_actuator_torque_Nm':peak_torque,
                          'maximum_native_contact_force_N':peak_contact,
                          'actuator_acceleration_over_0_25_count':excessive,
                          'common_global_actuator_bound_certified':False},
           'trace_path':str(path.relative_to(ROOT)), 'trace_sha256':sha(path)}
    if expected:
        row['endpoint_error_m'] = math.dist(bodies[0]['position'], expected[:2])
        row['heading_error_rad'] = abs((bodies[0]['heading']-expected[2]+math.pi)%(2*math.pi)-math.pi)
        row['passed'] = row['endpoint_error_m'] <= tolerances['unobstructed_endpoint_error_m'] and row['heading_error_rad'] <= tolerances['heading_error_rad']
    if pair or wall:
        row['maximum_contact_penetration_m'] = penetration
        row['passed'] = penetration <= tolerances['contact_penetration_m']
    if name == 'decision_delay_2s_then_drive_2s':
        row['maximum_pre_release_displacement_m'] = prerelease
        row['passed'] &= prerelease <= tolerances['delay_position_before_release_m']
    return row

def main():
    os.environ.update(CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    cfgpath = ROOT/'configs/vmas_microstep_development_v3.json'; cfg = json.loads(cfgpath.read_text())
    assert cfg['native_microsteps'] == [4, 10] and cfg['collision_force'] == [400, 800, 1600]
    pins = {'original_primitive_script':ROOT/'scripts/run_vmas_primitives.py',
            'vmas_core':ROOT/'cache/fidelity_packages/vmas/simulator/core.py',
            'vmas_diffdrive':ROOT/'cache/fidelity_packages/vmas/simulator/dynamics/diff_drive.py'}
    for key, path in pins.items():
        if sha(path) != cfg['source_pin'][key]: raise RuntimeError('registered source drift: '+key)
    out = ROOT/'work/fidelity'/('vmas-microstep-v3-'+sha(cfgpath)[:12]); out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(cfgpath, out/'contract.json'); shutil.copyfile(__file__, out/'runner.py')
    spec = importlib.util.spec_from_file_location('pinned_original_vmas', pins['original_primitive_script'])
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.torch.set_num_threads(1); m.torch.set_num_interop_threads(1)
    start = time.monotonic(); cpu = time.process_time(); rows = []
    with m.torch.no_grad():
        for n in cfg['native_microsteps']:
            for force in cfg['collision_force']:
                cases = [run_case(m, case, n, force, out/f'n{n}-force{force}-{case}.jsonl', cfg['original_tolerances']) for case in cfg['cases']]
                row = {'native_microsteps':n, 'collision_force':force, 'cases':cases, 'all_passed':all(c['passed'] for c in cases)}
                rows.append(row); print(json.dumps({'n':n, 'force':force, 'all_passed':row['all_passed']}), flush=True)
    report = {'schema':1, 'status':'executed_native_microstep_development_grid', 'confirmatory':False,
              'independent_validation':False, 'gpu_work':False, 'model_calls':0, 'rows':rows,
              'selected':next(({'native_microsteps':r['native_microsteps'], 'collision_force':r['collision_force']} for r in rows if r['all_passed']), None),
              'cpu_seconds':time.process_time()-cpu, 'wall_seconds':time.monotonic()-start,
              'config_sha256':sha(cfgpath), 'runner_sha256':sha(__file__), 'source_pin':cfg['source_pin'],
              'limits':cfg['limits']+['All measured poses, velocities, contact forces and actuator force spikes are retained; no projection or velocity repair.']}
    for key, path in pins.items():
        if sha(path) != cfg['source_pin'][key]: raise RuntimeError('source changed during native run')
    target = ROOT/'data/manifests/vmas_microstep_development_v3.json'; target.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'report':str(target.relative_to(ROOT)), 'selected':report['selected']}), flush=True)
if __name__ == '__main__': main()

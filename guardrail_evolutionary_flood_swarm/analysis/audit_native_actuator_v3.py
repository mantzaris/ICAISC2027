#!/usr/bin/env python3
"""Recompute native calibration gates directly from all retained microstep traces."""
import hashlib, json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
EXPECTED={'straight_5s':(2.5,0,0),'in_place_turn_2s':(0,0,1.),'curved_drive_4s':(math.sin(2),1-math.cos(2),2.),'bounded_acceleration_braking_6s':(2.,0,0),'decision_delay_2s_then_drive_2s':(1.,0,0)}
SECONDS={'straight_5s':5,'in_place_turn_2s':2,'curved_drive_4s':4,'bounded_acceleration_braking_6s':6,'decision_delay_2s_then_drive_2s':4,'wall_contact_6s':6,'two_body_contact_5s':5}
checks=0
def check(value,message):
    global checks
    checks+=1
    if not value:raise AssertionError(message)
def angle(x):return (x+math.pi)%(2*math.pi)-math.pi

def case_gate(case,rows,tol):
    last=rows[-1]['bodies'][0];expected=EXPECTED.get(case['case']);passed=True;values={}
    if expected:
        values['endpoint_error_m']=math.dist(last['position'],expected[:2]);values['heading_error_rad']=abs(angle(last['heading']-expected[2]))
        passed=values['endpoint_error_m']<=tol['unobstructed_endpoint_error_m'] and values['heading_error_rad']<=tol['heading_error_rad']
    if case['case']=='two_body_contact_5s':
        values['maximum_contact_penetration_m']=max(0.,max(.5-math.dist(*[b['position'] for b in r['bodies']]) for r in rows));passed=values['maximum_contact_penetration_m']<=tol['contact_penetration_m']
    if case['case']=='wall_contact_6s':
        values['maximum_contact_penetration_m']=max(0.,max(r['bodies'][0]['position'][0]+.25-2 for r in rows));passed=values['maximum_contact_penetration_m']<=tol['contact_penetration_m']
    if case['case']=='decision_delay_2s_then_drive_2s':
        values['maximum_pre_release_displacement_m']=max(math.hypot(*r['bodies'][0]['position']) for r in rows if r['time']<=2.+1e-10)
        passed &= values['maximum_pre_release_displacement_m']<=tol['delay_position_before_release_m']
    for key,value in values.items():check(abs(case[key]-value)<1e-10,key)
    check(case['passed']==passed,'raw gate mismatch');return passed

def main():
    original=json.loads((ROOT/'configs/fidelity_primitive_validation.json').read_text());tol=original['tolerances'];summary={};inputs={}
    for label,config,manifest,runner in [('vmas','vmas_microstep_development_v3','vmas_microstep_development_v3','scripts/run_vmas_microstep_development.py'),('gazebo','gazebo_actuator_development_v3','gazebo_actuator_development_v3','scripts/calibrate_gazebo_actuator.py')]:
        cfgpath=ROOT/'configs'/f'{config}.json';cfg=json.loads(cfgpath.read_text());path=ROOT/'data/manifests'/f'{manifest}.json';data=json.loads(path.read_text());inputs[str(path.relative_to(ROOT))]=sha(path)
        check(sha(cfgpath)==data['config_sha256'],'config identity');check(sha(ROOT/runner)==data['runner_sha256'],'runner identity')
        check((cfg.get('tolerances') or cfg['original_tolerances'])==tol,'unchanged original tolerances');results=[]
        expected_trials=6 if label=='vmas' else 2;check(len(data['rows'])==expected_trials,'finite trial count')
        for trial in data['rows']:
            check([c['case'] for c in trial['cases']]==original['cases'],'complete registered case bank');passes=[]
            for case in trial['cases']:
                rawpath=ROOT/case['trace_path'];check(sha(rawpath)==case['trace_sha256'],'raw hash');rows=[json.loads(line) for line in rawpath.read_text().splitlines()]
                dt=.1/trial['native_microsteps'] if label=='vmas' else .01
                check(len(rows)==round(SECONDS[case['case']]/dt)==case['native_steps'],'native step count')
                excessive=0;peakforce=peaktorque=peakcontact=0.
                for index,row in enumerate(rows):
                    check(abs(row['time']-(index+1)*dt)<1e-10,'native clock')
                    for body_index,b in enumerate(row['bodies']):
                        check(all(math.isfinite(v) for v in b['position']+b['velocity']+[b['heading'],b['angular_velocity']]),'finite native state')
                        if label=='vmas':
                            check(max(abs(b['total_native_force'][i]-b['actuator_force'][i]-b['contact_force'][i]) for i in range(2))<1e-10,'force decomposition')
                            acceleration=math.hypot(*b['actuator_force'])/b['mass'];check(abs(acceleration-b['actuator_acceleration_norm'])<1e-10,'actuator acceleration')
                            peakforce=max(peakforce,math.hypot(*b['actuator_force']));peaktorque=max(peaktorque,abs(b['actuator_torque']));peakcontact=max(peakcontact,math.hypot(*b['contact_force']));excessive+=acceleration>.250001
                        else:
                            previous=rows[index-1]['bodies'][body_index]['heading'] if index else (0. if body_index==0 else math.pi)
                            check(abs(angle(b['native_heading_before']-previous))<1e-9,'feedback reads prior native state')
                            error=angle(b['desired_heading']-previous);check(abs(error-b['heading_error'])<1e-9,'shortest angle feedback')
                            v,w=b['desired_twist'];command=max(-1.,min(1.,w+trial['heading_feedback_gain_per_s']*error))
                            check(abs(command-b['actuator_yaw_command'])<1e-9,'bounded declared yaw feedback')
                            check(max(abs(b['wheel_command'][j]-(v+(-1 if j==0 else 1)*command*.4/2)/.1) for j in range(2))<1e-9,'declared wheel mapping')
                            check(abs(b['desired_heading']-((0. if body_index==0 else math.pi)+w*index*dt))<1e-9,'command-derived target phase')
                if label=='vmas':
                    f=case['force_audit'];check(f['actuator_acceleration_over_0_25_count']==excessive,'force spike count')
                    for key,value in [('maximum_actuator_force_N',peakforce),('maximum_actuator_torque_Nm',peaktorque),('maximum_native_contact_force_N',peakcontact)]:check(abs(f[key]-value)<1e-10,key)
                passes.append(case_gate(case,rows,tol))
            check(trial['all_passed']==all(passes),'trial gate');results.append({'parameters':{k:v for k,v in trial.items() if k not in ['cases','all_passed']},'all_passed':all(passes)})
        if label=='vmas':
            chosen=next((r['parameters'] for r in results if r['all_passed']),None);check(chosen==data['selected'],'first passing configuration')
        else:
            chosen=next((r['parameters']['heading_feedback_gain_per_s'] for r in results if r['all_passed']),None);check(chosen==data['selected_gain'],'first passing configuration')
        summary[label]={'trials':results,'selected':chosen,'case_count':sum(len(r['cases']) for r in data['rows'])}
    report={'schema':1,'status':'all_retained_native_microstep_gates_recomputed','checks':checks,'inputs_sha256':inputs,'script_sha256':sha(__file__),'summary':summary,'independent_validation':False,'limits':['Independent computation from retained raw records, not a new physical validation set.','All source failures, physical discrepancies and actuator force spikes remain retained.']}
    (ROOT/'data/manifests/native_actuator_v3_raw_audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()

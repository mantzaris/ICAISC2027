#!/usr/bin/env python3
"""Independent reconciliation of frozen adapter validation and transfer evidence."""
import gzip,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
checks=0
def check(ok,message):
    global checks;checks+=1
    if not ok:raise AssertionError(message)
def records(path):
    with gzip.open(path,'rt') as stream:return [json.loads(line) for line in stream]
def distance_to_rect(position,rectangle):
    x,y=position;x0,y0,x1,y1=rectangle
    return math.hypot(x-max(x0,min(x1,x)),y-max(y0,min(y1,y)))
def main():
    manifest=ROOT/'data/manifests/native_adapter_validation_v3.json';data=json.loads(manifest.read_text());folder=ROOT/data['path'];cfg=json.loads((folder/'contract.json').read_text())
    check(sha(folder/'contract.json')==data['config_sha256'],'frozen contract')
    check(sha(folder/'runner.py')==data['runner_sha256'],'frozen runner')
    for name,expected in data['source_sha256'].items():check(sha(folder/'source/gprme'/name)==expected,'frozen package')
    for name,expected in data['external_sha256'].items():check(sha(folder/'workers'/name)==expected,'frozen worker')
    check(len(data['validation'])==9 and len(data['episodes'])==6,'complete fixed bank')
    case_by_name={c['name']:c for c in cfg['validation_cases']};summary=[]
    for scope,rows in [('validation',data['validation']),('episodes',data['episodes'])]:
        for row in rows:
            path=ROOT/row['path']
            for name,expected in row['artifact_sha256'].items():check(sha(path/name)==expected,'artifact hash')
            for name,expected in row['native_artifact_sha256'].items():check(sha(ROOT/name)==expected,'native artifact hash')
            ticks=records(path/'physics_ticks.jsonl.gz');case=case_by_name[row['case']] if scope=='validation' else None
            expected_steps=round((case['seconds'] if case else cfg['horizon'])/.1);check(len(ticks)==expected_steps,'full native/reference tick count')
            previous={'h0':case['start']} if case else row['initial_positions'];travel=0.;peak_motor=0.;peak_endpoint_penetration=0.;peak_micro_pair=0.;peak_micro_obstacle=0.;peak_request=0.;peak_contact=0.
            obstacles=((18.,8.,22.,14.),(18.,26.,22.,32.)) if (case is None or case['obstacles']) else ()
            for index,tick in enumerate(ticks):
                check(abs(tick['time']-(index+1)*.1)<1e-7,'causal clock');bodies=tick['bodies'];names=list(bodies)
                for i,name in enumerate(names):
                    body=bodies[name];pos=body['position'];travel+=math.dist(previous[name],pos);previous[name]=pos
                    check(all(math.isfinite(x) for x in pos+[body['speed'],body['heading'],body['energy']]),'finite physical state')
                    for other in names[i+1:]:peak_endpoint_penetration=max(peak_endpoint_penetration,.5-math.dist(pos,bodies[other]['position']))
                    for rectangle in obstacles:peak_endpoint_penetration=max(peak_endpoint_penetration,.25-distance_to_rect(pos,rectangle))
                    if row['engine']!='reference':
                        native=tick['native_states'][name];check(native['position']==pos and native['heading']==body['heading'],'native pose provenance')
                        check(abs(math.hypot(*native['velocity'])-body['speed'])<1e-12,'actual native velocity feedback')
                if row['engine']=='motor_bounded_vmas_v3':
                    for audit in tick['motor_audit']['hosts'].values():
                        peak_motor=max(peak_motor,audit['maximum_motor_acceleration']);peak_request=max(peak_request,audit['maximum_requested_motor_acceleration']);peak_contact=max(peak_contact,audit['maximum_native_contact_force'])
                        check(audit['maximum_motor_acceleration']<=.250001,'bounded motor, distinct from impact')
                    peak_micro_pair=max(peak_micro_pair,tick['motor_audit']['maximum_microstep_pair_penetration_m'])
                if row['engine']=='calibrated_gazebo_v3':
                    micro=tick['native_microstates'];check(len(micro)==10,'ten actual native substeps');check(micro[-1]['states']==tick['native_states'],'native response endpoint')
                    for step in micro:
                        for name,actuator in step['actuator'].items():check(abs(actuator['yaw_command'])<=1.,'bounded actuator yaw')
                        entries=list(step['states'].values())
                        for i,b in enumerate(entries):
                            for other in entries[i+1:]:peak_micro_pair=max(peak_micro_pair,.5-math.dist(b['position'],other['position']))
                            for rectangle in obstacles:peak_micro_obstacle=max(peak_micro_obstacle,.25-distance_to_rect(b['position'],rectangle))
            check(abs(peak_endpoint_penetration-row['maximum_endpoint_penetration_m'])<1e-12,'penetration summary')
            if row['engine']=='motor_bounded_vmas_v3':check(abs(peak_motor-row['maximum_motor_acceleration'])<1e-12,'motor summary')
            result={'scope':scope,'engine':row['engine'],'peak_endpoint_penetration_m':peak_endpoint_penetration,'recorded_peak_native_micro_pair_penetration_m':peak_micro_pair,'recorded_peak_native_micro_obstacle_penetration_m':peak_micro_obstacle if row['engine']=='calibrated_gazebo_v3' else None,'maximum_motor_acceleration':peak_motor if row['engine']=='motor_bounded_vmas_v3' else None}
            if case:
                goal_error=math.dist(ticks[-1]['bodies']['h0']['position'],case['target']);check(abs(goal_error-row['final_goal_error_m'])<1e-12,'actual goal error')
                expected=goal_error<=.02 and peak_endpoint_penetration<=.05 and (row['engine']!='motor_bounded_vmas_v3' or peak_motor<=.250001)
                check(expected==row['passed'],'registered validation gate');result.update(case=row['case'],passed=expected,goal_error_m=goal_error)
            else:
                metrics=json.loads((path/'metrics.json').read_text());check(metrics==row['metrics'],'metrics identity')
                check(metrics['physics_steps']==1800 and metrics['status']=='completed' and metrics['model_requests']==0,'complete CPU-only policy episode')
                check(abs(travel-row['0.1s_trajectory_chord_sum_m'])<1e-8,'travel summary')
                events=records(path/'events.jsonl.gz');check(events[0]['engine']==metrics['engine']==row['backend_identity']['engine'],'engine provenance')
                if row['engine']=='motor_bounded_vmas_v3':check(abs(peak_request-row['maximum_requested_motor_acceleration'])<1e-12 and abs(peak_contact-row['maximum_contact_force'])<1e-12,'requested motor/contact summaries')
                result.update(seed=row['seed'],valid_tasks=metrics['valid_tasks'],weighted_completion=metrics['completion'],trajectory_chord_sum_m=travel)
            if row['engine']=='calibrated_gazebo_v3':
                traces=[ROOT/p for p in row['native_artifact_sha256'] if p.endswith('native_trace.jsonl')];check(len(traces)==1,'native trace count');native=[json.loads(line) for line in traces[0].read_text().splitlines()]
                check(len(native)==len(ticks),'native server iteration count')
                for n,t in zip(native,ticks):check(n['states']==t['native_states'] and n['microstates']==t['native_microstates'],'native process/parent exact data match')
            summary.append(result)
    report={'schema':1,'status':'passed_frozen_native_adapter_artifact_reconciliation','manifest_sha256':sha(manifest),'audit_script_sha256':sha(__file__),'checks':checks,'rows':summary,'full_fidelity_gate_passed':False,'limits':['This recomputes recorded outcomes; it does not establish external physical validity or method ranking.','VMAS motor/contact microstep maxima are instrumented meters, not independently reconstructed force vectors in full episodes; primitive calibration vectors are retained separately.','Gazebo motor-force compliance remains unmeasured.','Onlyhealthy2seeds; host-fault/snapshot and real-data fidelity remain unresolved.']}
    (ROOT/'data/manifests/native_adapter_validation_v3_audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()

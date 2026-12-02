#!/usr/bin/env python3
"""Render a checksum-bound explanatory episode; never runs inference or simulation."""
import argparse
import collections
import gzip
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

ROOT = Path(__file__).resolve().parents[1]
TEAL = '#087f8c'
DARK = '#203746'
RED = '#be493c'
BLUE = '#3269a8'
GRAY = '#84919a'
PALE = '#edf5f7'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def reference(path):
    path = Path(path)
    return {'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def extract():
    options_path = ROOT / 'manuscript/compact_title_v2/figure_options.json'
    options = read(options_path)
    results_path = ROOT / 'data/manifests/compact_study_results_v1.json'
    results = read(results_path)
    registry_path = ROOT / 'data/manifests/compact_selected_inputs_v1/world_registry.json'
    registry = read(registry_path)
    first_host_world = next(w for w in registry['phase_order']['test']
                            if registry['worlds'][w]['regime'] == 'host')
    require(first_host_world == options['world_id'] == 'test-n8-81002', 'Case selection changed')
    matches = [r for r in results['records'] if r['phase'] == 'test' and r['method'] == 'FULL'
               and r['world_id'] == first_host_world and r['policy_seed'] == 3100]
    require(len(matches) == 1, 'Expected one first-cohort case')
    row = matches[0]
    result_path = Path(row['result_path'])
    require(sha(result_path) == row['result_sha256'] == options['result_sha256'], 'Changed episode result')
    result = read(result_path)
    directory = Path(result['metrics']['directory'])
    required = ['events.jsonl.gz', 'network_events.jsonl.gz', 'trajectory.jsonl.gz',
                'ledger.jsonl', 'declaration.json']
    for name in required:
        require(sha(directory / name) == result['metrics']['artifacts'][name]['sha256'],
                'Changed raw evidence: ' + name)
    def records(name):
        with gzip.open(directory / name, 'rt') as f:
            return [json.loads(line) for line in f]
    events = records('events.jsonl.gz')
    network = records('network_events.jsonl.gz')
    trajectory = records('trajectory.jsonl.gz')
    world_record = registry['worlds'][first_host_world]
    require(hashlib.sha256(canonical(world_record['world']).encode()).hexdigest()
            == world_record['world_sha256'], 'Changed declared world')
    require(world_record['world']['host_failure'] == [90.0, 'h2'], 'Different declared failure')
    declaration = read(directory / 'declaration.json')
    sys.path.insert(0, str(ROOT / 'src'))
    from gprme.native_evaluation import world_from_record
    spec = importlib.util.spec_from_file_location('storyboard_audit', ROOT / 'analysis/analyze_compact_study_v2.py')
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    completed, service = audit.recompute_service(events, network, world_from_record(world_record),
                                                 world_record['world']['tasks'], declaration['policy']['genome'])
    activity = audit.activity(events, directory / 'ledger.jsonl', 180.0, bodies=8)
    require(activity['charged_at_start'] == activity['charged_at_end'] == 8
            and activity['alive_at_end'] == 7 and activity['role_changes'] == 0, 'Unexpected activity')
    require(not any(e['kind'] in ('child_reserved', 'child_started', 'role_changed') for e in events),
            'Do not omit exercised replication or roles')
    failure = [e for e in events if e['kind'] == 'host_failed']
    require(failure == [{'host': 'h2', 'kind': 'host_failed', 'time': 90.0}], 'Unexpected failure events')
    obs = next(e for e in events if e['kind'] == 'observation' and e['id'] == 'of52f0f12eb74d200')
    require(obs['time'] == obs['acquired'] == 118.7 and obs['host'] == 'h7' and obs['sensor'] == 's7',
            'Unexpected post-failure acquisition')
    transmission = [e for e in events if e['kind'] == 'primitive_executed' and e['op'] == 'transmit'
                    and e['agent'] == 'a7' and e['time'] == 118.8]
    require(len(transmission) == 1 and transmission[0]['args'] == ['g1', '$sample'], 'Different transmission')
    binding = [e for e in events if e['kind'] == 'plan_reference_resolved'
               and e['agent'] == 'a7' and e['time'] == 118.8]
    require(len(binding) == 1 and binding[0]['observation'] == obs['id'], 'Sample binding mismatch')
    message = [e for e in network if e.get('message') == 'm646']
    require(len(message) == 2 and message[0]['kind'] == 'message_queued' and message[0]['time'] == 118.8
            and message[1]['kind'] == 'message_delivered' and message[1]['time'] == 120.7
            and all(e['sender'] == 'h7' and e['receiver'] == 'g1' for e in message), 'Delivery differs')
    require(completed['t14'] == {'time': 120.7, 'observations': [obs['id']]}, 'Different task completion')
    snapshots = [next(r for r in trajectory if r['time'] == t) for t in (89.0, 90.0, 120.0, 121.0, 180.0)]
    require(sum(v[4] for v in snapshots[0]['bodies'].values()) == 8, 'Wrong initial alive count')
    for snapshot in snapshots[1:]:
        require(sum(v[4] for v in snapshot['bodies'].values()) == 7
                and snapshot['bodies']['h2'][4] is False
                and snapshot['credits'] == {'A': 7, 'F': 8, 'P': 0, 'Q': 1}, 'Wrong failure state')
    tasks = []
    for task in world_record['world']['tasks']:
        tasks.append(dict(task, completed_at=completed.get(task['id'], {}).get('time'),
                          status='completed' if task['id'] in completed else 'not_completed'))
    numerator = sum(t['weight'] for t in tasks if t['status'] == 'completed')
    denominator = sum(t['weight'] for t in tasks)
    require(len(tasks) == row['task_count'] == 16 and len(completed) == row['valid_tasks'] == 3
            and numerator == row['weighted_numerator'] == 5 and denominator == row['weighted_denominator'] == 28,
            'Outcome does not match audited result')
    timeline = [{'time': 0.0, 'completed_tasks': 0, 'weighted_points': 0}]
    for time in sorted({c['time'] for c in completed.values()}):
        ids = {t for t, c in completed.items() if c['time'] <= time}
        timeline.append({'time': time, 'completed_tasks': len(ids),
                         'weighted_points': sum(t['weight'] for t in tasks if t['id'] in ids)})
    timeline.append({'time': 180.0, 'completed_tasks': 3, 'weighted_points': 5})
    return {'schema': 'gprme.episode_storyboard_evidence.v1',
            'status': 'recorded_case_hashes_service_chain_and_ledger_rechecked',
            'case': {'world_id': first_host_world, 'method': 'FULL', 'policy_seed': 3100},
            'selection': 'Post-hoc explanatory illustration of the first registered host-failure core world and first policy cohort; not selected as typical or as a superiority example.',
            'source_references': [reference(p) for p in [options_path, results_path, registry_path, result_path,
                                  ROOT / 'analysis/analyze_compact_study_v2.py',
                                  ROOT / 'src/gprme/native_evaluation.py', *[directory / n for n in required]]],
            'source_result_canonical_sha256': hashlib.sha256(canonical(results).encode()).hexdigest(),
            'failure': failure[0], 'observation': obs, 'transmission': transmission[0],
            'message': message, 'completed_tasks': completed, 'tasks': tasks, 'timeline': timeline,
            'snapshots': snapshots, 'service_recheck': service, 'activity_recheck': activity,
            'outcome': {'task_count': 16, 'completed': 3, 'not_completed': 13, 'weighted_numerator': 5,
                        'weighted_denominator': 28, 'completion': 5 / 28},
            'display_contract': 'Robot locations are schematic, not trajectory coordinates. Only the one checked h7-to-g1 evidence message is drawn. Diagram status at120.7s agrees with both adjacent recorded snapshots.',
            'limitations': 'Continued service after failure; no claim of restored throughput, adaptive replication, role reassignment, comparative superiority or field readiness.',
            'actual_new_model_calls': 0, 'new_training_transitions': 0}


def robot(ax, x, y, label, color=TEAL, failed=False):
    width, height = .105, .080
    for dx in (-.059, .059):
        for dy in (-.025, .025):
            ax.add_patch(Rectangle((x + dx - .012, y + dy - .014), .024, .028,
                                   facecolor=DARK, edgecolor='none', zorder=5))
    ax.add_patch(FancyBboxPatch((x - width / 2, y - height / 2), width, height,
                              boxstyle='round,pad=.003,rounding_size=.015', fc=color,
                              ec='white', lw=.9, zorder=6))
    ax.add_patch(Circle((x, y + .002), .016, facecolor='white', edgecolor='none', zorder=7))
    if failed:
        ax.plot([x-.045,x+.045],[y-.035,y+.035],color='white',lw=2,zorder=8)
        ax.plot([x-.045,x+.045],[y+.035,y-.035],color='white',lw=2,zorder=8)
    ax.text(x, y - .102, label, ha='center', va='center', fontsize=14, color=color if failed else DARK)


def gateway(ax, x, y, label):
    ax.add_patch(Rectangle((x-.034, y-.026), .068, .052, fc=BLUE, ec='none', zorder=5))
    ax.plot([x,x],[y+.026,y+.065],color=BLUE,lw=1.8)
    ax.add_patch(Circle((x,y+.070),.012,fc=BLUE,ec='none'))
    ax.text(x,y+.115,label,ha='center',va='center',fontsize=14,color=BLUE)


def draw(data, out):
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':14, 'pdf.fonttype':42,
                         'axes.spines.top':False, 'axes.spines.right':False, 'savefig.dpi':220})
    fig = plt.figure(figsize=(8.2,5.8), facecolor='white')
    fig.text(.035,.985,'Recorded example: service after a robot failure',fontsize=18,fontweight='bold',color=DARK,va='top')
    scene_y, scene_h = .43, .40
    labels = [('(a) Monitoring', '89 s | 8 active'),
              ('(b) Host loss', '90 s | 7 active'),
              ('(c) Later delivery', '120.7 s | 7 active')]
    positions = {'h0':(.17,.40),'h1':(.32,.40),'h4':(.17,.63),'h5':(.32,.63),
                 'h2':(.52,.40),'h6':(.52,.63),'h3':(.73,.40),'h7':(.83,.63)}
    for i,(title,subtitle) in enumerate(labels):
        ax = fig.add_axes([.035+i*.327,scene_y,.303,scene_h]);ax.set(xlim=(0,1),ylim=(0,1));ax.set_axis_off()
        ax.add_patch(FancyBboxPatch((.005,.015),.99,.97,boxstyle='round,pad=0,rounding_size=.035',
                                    fc='#f4f8fa',ec='#d5e0e5',lw=.9))
        fig.text(.035+i*.327,.925,title,fontsize=15,fontweight='bold',color=DARK,va='top')
        fig.text(.035+i*.327,.883,subtitle,fontsize=14,color=GRAY,va='top')
        gateway(ax,.20,.81,'g0');gateway(ax,.83,.81,'g1')
        for name,(x,y) in positions.items():
            robot(ax,x,y,name,color=RED if name=='h2' and i else TEAL,failed=name=='h2' and i>0)
        if i==0:
            ax.text(.5,.105,'Water-level monitoring',ha='center',va='center',fontsize=14,color=GRAY)
        if i==1:
            ax.text(.5,.105,'h2 unavailable',ha='center',va='center',fontsize=14,color=RED)
        if i==2:
            ax.add_patch(FancyArrowPatch((.83,.685),(.83,.778),arrowstyle='-|>',mutation_scale=15,
                                         color=TEAL,lw=2,zorder=9))
            ax.add_patch(Circle((.83,.63),.067,fill=False,ec=TEAL,lw=1.4,zorder=4))
            ax.text(.5,.12,'h7 samples 118.7 s\nSends to g1 at 118.8 s',ha='center',va='center',fontsize=14,color=TEAL)
    fig.text(.035,.397,"Guardrail keeps h2's credit charged: 7 active + 1 quarantined.",fontsize=14,color=DARK,va='top')
    ax=fig.add_axes([.075,.135,.565,.17])
    ax.set_title('(d) Completed tasks',loc='left',fontweight='bold',fontsize=14,pad=8)
    ax.axvspan(90,180,color=RED,alpha=.035)
    ax.step([x['time'] for x in data['timeline']],[x['completed_tasks'] for x in data['timeline']],where='post',lw=2.1,color=TEAL)
    ax.scatter([48.7,120.7],[2,3],s=27,color=TEAL,zorder=5)
    ax.axvline(90,color=RED,ls='--',lw=1.2)
    ax.text(92,0.35,'Host loss',color=RED,fontsize=14,rotation=90,va='bottom')
    ax.text(48.7,2.18,'48.7 s: 2 tasks',ha='center',fontsize=13)
    ax.text(136,3.13,'120.7 s: +1',ha='center',fontsize=14,color=TEAL)
    ax.set(xlim=(0,180),ylim=(0,3.8),xticks=[0,60,90,120,180],yticks=[0,1,2,3],xlabel='Simulation time (s)')
    ax.grid(axis='y',alpha=.16);ax.set_axisbelow(True);ax.tick_params(labelsize=14)
    ax.spines['left'].set_color('#c1cbd0');ax.spines['bottom'].set_color('#c1cbd0')
    stats=fig.add_axes([.70,.117,.27,.205]);stats.set_axis_off()
    stats.text(0,1,'Episode outcome',fontsize=14,fontweight='bold',color=DARK,va='top')
    stats.text(0,.73,'3 / 16 tasks',fontsize=20,fontweight='bold',color=TEAL,va='top')
    for j in range(16):
        x=(j%8)*.112;y=.37-(j//8)*.13
        stats.add_patch(Rectangle((x,y),.075,.085,fc=TEAL if j<3 else '#e5eaed',ec=TEAL if j<3 else '#bcc7cc',lw=.7))
    stats.text(0,.18,'13 not completed',fontsize=14,color=GRAY,va='top')
    stats.text(0,-.02,'17.9% weighted (5/28)',fontsize=14,color=DARK,va='top')
    fig.text(.035,.014,'Recorded events and counts; robot positions are schematic.',fontsize=14,color=GRAY)
    fig.savefig(out/'figure1_episode_storyboard.pdf',bbox_inches='tight',pad_inches=.06)
    fig.savefig(out/'figure1_episode_storyboard.png',bbox_inches='tight',pad_inches=.06)
    fig.savefig(out/'figure1_episode_storyboard.svg',bbox_inches='tight',pad_inches=.06)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--evidence',type=Path,help='Render a previously checked derived evidence file')
    parser.add_argument('--evidence-sha256',help='Required SHA-256 when using --evidence')
    args=parser.parse_args()
    require(not args.out.exists(),'New output directory required; previous attempts retained')
    args.out.mkdir(parents=True)
    shutil.copyfile(__file__,args.out/'renderer.py')
    if args.evidence is not None:
        require(args.evidence_sha256 is not None and sha(args.evidence)==args.evidence_sha256, 'Derived evidence hash required and must match')
        data=read(args.evidence)
        require(data['status']=='recorded_case_hashes_service_chain_and_ledger_rechecked', 'Unverified evidence status')
    else:
        require(args.evidence_sha256 is None, '--evidence required with its hash')
        data=extract()
    (args.out/'evidence.json').write_text(json.dumps(data,indent=2)+'\n')
    draw(data,args.out)
    manifest={'schema':'gprme.episode_storyboard_render.v1','status':'rendered_pending_visual_review',
              'evidence_mode':'retained_derived_hash_only' if args.evidence else 'raw_records_rechecked',
              'renderer_sha256':sha(__file__),'evidence_sha256':sha(args.out/'evidence.json'),
              'artifacts':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in args.out.glob('figure1_episode_storyboard.*')},
              'actual_new_model_calls':0,'new_training_transitions':0}
    (args.out/'render_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'status':manifest['status'],'output':str(args.out),'outcome':data['outcome'],'actual_new_model_calls':0}))

if __name__=='__main__':
    main()

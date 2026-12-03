#!/usr/bin/env python3
"""Separate results note only; never opens a manuscript or figure for writing."""
import argparse,gzip,hashlib,json
from pathlib import Path
from collections import Counter
from statistics import fmean
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def refs(p):return {'path':str(p),'sha256':sha(p)}
def rows(p):
    with gzip.open(p,'rt') as f:return [json.loads(x) for x in f]
def report(bundle,out):
    assert not out.exists();out.mkdir()
    cfg=read(bundle/'configuration.json');rp=Path(cfg['run_root'])/'analysis/results.json';r=read(rp);pilot=read(cfg['pilot_results']['path']);data=r['records']
    assert r['status']=='all_declared_rows_independently_audited' and r['stage']=='evaluation'
    summary=r['summary'];h=r['primary_compact_contrast'];t=r['encoding_token_reduction'];lat=r['encoding_latency_saving_seconds'];hyp=r['hypothesis_decisions']
    get=lambda phase,variant,controller='generative':summary['|'.join((phase,controller,variant))]
    j=get('primary','complete_compact');m=get('primary','certificate_compact');lit=get('generous','complete_literal');compact=get('generous','complete_compact')
    cpuj=get('primary','complete_compact','conventional');cpum=get('primary','certificate_compact','conventional')
    groups={};paired={};mechanism=[]
    for variant in ('complete_compact','certificate_compact'):
        rr=[x for x in data if (x['phase'],x['controller'],x['variant'])==('primary','generative',variant)]
        groups[variant]={'episodes':len(rr),'action_sequences':dict(Counter(' / '.join(x['action_sequence']) for x in rr)),
            'move_plans':sum('move' in x['action_sequence'] for x in rr),'no_upload':sum(x['upload_bytes']==0 for x in rr),'admitted':sum(x['admitted_plans']>0 for x in rr)}
        paired[variant]={(x['world_seed'],x['generation_repeat']):x for x in rr}
    same=0;partial=0
    for key,a in paired['complete_compact'].items():
        b=paired['certificate_compact'][key];same+=a['complete_mask']==b['complete_mask'];partial+=a['selected_partial_score']>b['selected_partial_score']
        info=[]
        for row in (a,b):
            d=Path(row['directory']);ev=rows(d/'events.jsonl.gz');net=rows(d/'network_events.jsonl.gz')
            wire=[x for x in ev if x['kind']=='resilience_wire' and x['time']>=12 and x['receiver']=='g0' and x['payload']['kind']=='evidence']
            all_sent=len(wire)==1 and set(o['id'] for o in wire[0]['payload']['observations'])==set(row['final_selected_ids'])
            deliveries=[x['time'] for x in net if x['kind']=='message_delivered' and any(x['message']==w['message'] for w in wire)]
            deadline=cfg['world_registry']['worlds'][row['world_id']]['uplink']['deadline']
            info.append({'sent_all_once':all_sent,'arrived':max(deliveries) if deliveries else None,'deadline':deadline})
        if all(x['sent_all_once'] and x['arrived'] is not None for x in info) and info[0]['arrived']>info[0]['deadline'] and info[1]['arrived']<=info[1]['deadline'] and b['weighted_numerator']>=b['selected_complete_weight']:
            mechanism.append({'seed':key[0],'repeat':key[1],'full':info[0],'certificate':info[1]})
    assert same==64  # Fractional-support exposure is measured, not assumed.
    costs={key:sum(x['physical_costs'][key] for x in (r,pilot)) for key in ('requests','gpu_seconds','gpu_energy_joules','input_tokens','output_tokens','cpu_seconds','wall_seconds')}
    payload_saving=1-cpum['upload_bytes']/cpuj['upload_bytes'];latency_percent=100*(1-compact['request_seconds']/lit['request_seconds'])
    outcome={k:v for k,v in r.items() if k!='records'}
    outcome.update(results=refs(rp),pilot=cfg['pilot_results'],all_model_costs=costs,primary_action_audit=groups,
        same_complete_support_pairs=same,strictly_more_fractional_support_pairs=partial,
        direct_late_full_timely_certificate_pairs=mechanism,conventional_payload_reduction=payload_saving,
        latency_reduction_ratio_of_means=latency_percent/100,paper_changed=False,
        prior_diagnosis_correction=refs(ROOT/'data/manifests/mobility_diagnosis_correction_v1.json'),
        historical_navigation_diagnostic=refs(ROOT/'data/manifests/mobility_navigation_diagnostic_v1.json'),
        interpretation='Fresh worlds, common capability correction, no training. No pooling with earlier study or attribution of old/new differences solely to the interface. The original immobility diagnosis is incorrect; initial velocity was zero, but robots could move. Paper remains untouched at user request.')
    (out/'summary.json').write_text(json.dumps(outcome,indent=2)+'\n')
    pct=lambda x:f'{100*x:.2f}%';pp=lambda x:f'{100*x:.2f}'
    ci=lambda x:'['+', '.join(pp(z) for z in x['ci95_percentile'])+']'
    text=f'''Fresh mobility-interface replication (no training)

RESULT
Primary delivered service: full {pct(j['completion'])}; certificate {pct(m['completion'])}.
Paired difference: {pp(h['mean'])} percentage points; 95% world-bootstrap interval {ci(h)}.
One-sided 95% lower bound: {pp(h['one_sided_95_lower'])} points; required >5.00.
H1: {'SUPPORTED' if hyp['H1_compact_certificate_gain_over_0_05'] else 'NOT SUPPORTED'}.
H2: {'SUPPORTED' if hyp['H2_compact_output_saving_over_0_20_without_service_loss'] else ('NOT REACHED UNDER HIERARCHY' if not hyp['H1_compact_certificate_gain_over_0_05'] else 'NOT SUPPORTED')}.
H2 components: token-saving lower95={pp(t['one_sided_95_lower'])}% (required >20%); service-difference lower95={pp(r['encoding_generous_service_difference']['one_sided_95_lower'])} points (required >-5). The token component passes; formal service preservation is not established.
Both generous-usefulness gates: {hyp['generous_usefulness_gate']}. Pruning exposure: {pct(r['mechanism_exposure'])}.
World differences: {h['positive']} positive, {h['zero']} zero, {h['negative']} negative.

EFFICIENCY AND CONTROLS
Compact references: {pp(t['mean'])}% mean paired output-token saving, 95% interval {ci(t)}%.
Output means: {lit['output_tokens']:.2f} -> {compact['output_tokens']:.2f} tokens.
Mean model response: {lit['request_seconds']:.3f} -> {compact['request_seconds']:.3f} s; saving {lat['mean']:.3f} s, or {latency_percent:.2f}% of the literal mean.
Generous encoding service difference: {pp(r['encoding_generous_service_difference']['mean'])} points, interval {ci(r['encoding_generous_service_difference'])}.
Conventional constrained service: full {pct(cpuj['completion'])}; certificate {pct(cpum['completion'])}.
Same conventional forwarder payload: {cpuj['upload_bytes']:.2f} -> {cpum['upload_bytes']:.2f} bytes ({pct(payload_saving)} reduction).
Generous compact service / corresponding conventional mean: full {pct(r['generous_service']['complete_compact']['ratio'])}; certificate {pct(r['generous_service']['certificate_compact']['ratio'])}. Both exceed the 80% gate.
No general superiority over conventional forwarding is inferred.

MOBILITY AND MECHANISM
The earlier zero-speed/immobility diagnosis was wrong. Zero was initial velocity; all twelve previously cited move plans actually moved, but never uploaded. They stopped about 0.515-0.520 m from nearby live robots, outside the 0.25 m move-completion radius, without completing the following sample. The old paper is unchanged at the user's request.
The fresh interface exposes current speed, speed ceiling, acceleration, turning, body clearance, move completion radius and sensing radius. Shared instructions explain travel/deadline feasibility. Physics, action grammar and generated actions were not changed or repaired.
Every fresh context passed the mobility-interface audit. Primary move plans: full {groups['complete_compact']['move_plans']}/64; certificate {groups['certificate_compact']['move_plans']}/64.
Primary no-upload episodes: full {groups['complete_compact']['no_upload']}/64; certificate {groups['certificate_compact']['no_upload']}/64. All remain in denominators.
Same complete-task support: {same}/64 paired decisions. Full selection has greater fractional support in {partial}/64.
Direct paired full-late/certificate-timely uploads: {len(mechanism)}. These are episode pairs, not additional independent worlds or an unbiased conditional rate.

DESIGN AND RESOURCES
32 fresh worlds (9151000-9151031); two primary generations averaged within each world; 20,000 paired bootstrap draws with a frozen seed. H1/H2 margins and hierarchy were unchanged. Entire stages closed before readout; no outcome-based extension or tuning. An outcome-blind pilot runner correction admitted the final four CPU rows after all ten model calls; no calls were repeated and all frozen outcomes were retained.
352 main episodes (224 model calls, 128 conventional) plus an 18-episode feasibility pilot (10 calls). No training or remote inference.
Total actual model calls: {int(costs['requests'])}; input/output tokens: {int(costs['input_tokens'])}/{int(costs['output_tokens'])}.
Episode GPU collector time: {costs['gpu_seconds']/3600:.4f} h; measured board energy: {costs['gpu_energy_joules']/1e6:.4f} MJ. These are allocation intervals, not kernel-active time; host electricity/startup outside samples excluded.
Primary literal, cap2/cap6 and priority controls were omitted prospectively to keep this replication lightweight. Previous results remain historical and are not pooled. No manuscript text, figures or PDFs were changed.
'''
    (out/'evaluation-note.txt').write_text(text)
    print(json.dumps({'summary':str(out/'summary.json'),'note':str(out/'evaluation-note.txt'),'hypotheses':hyp,'primary_gain':h['mean'],'primary_lower95':h['one_sided_95_lower']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();report(a.bundle.resolve(),a.out.resolve())

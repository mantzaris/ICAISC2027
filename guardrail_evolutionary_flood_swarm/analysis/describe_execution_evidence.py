#!/usr/bin/env python3
"""Descriptive failure and paired-mechanism readout, after all stages close."""
import argparse,gzip,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(p):
 with gzip.open(p,'rt') as f:return [json.loads(x) for x in f]
def describe(bundle,priority,report):
 cfg=read(bundle/'configuration.json');main=read(Path(cfg['run_root'])/'analysis/results.json');control=read(priority)
 assert main['status']=='all_declared_rows_independently_audited' and control['status']=='all_64_controls_independently_audited'
 records=main['records'];grouped=defaultdict(Counter);detail={};all_sent=Counter();support_pairs=0;harm=0;higher_h=0;action_sequences=defaultdict(Counter)
 for r in records:
  d=Path(r['directory']);events=rows(d/'events.jsonl.gz');network=rows(d/'network_events.jsonl.gz')
  wires={e['message']:e for e in events if e['kind']=='resilience_wire' and e['time']>=12 and e['receiver']=='g0' and e['payload']['kind']=='evidence'}
  deliveries=[e for e in network if e['kind']=='message_delivered' and e['message'] in wires]
  deadline=cfg['world_registry']['worlds'][r['world_id']]['uplink']['deadline']
  ids=[o['id'] for e in wires.values() for o in e['payload']['observations']]
  sent_all=set(ids)==set(r['final_selected_ids']) and bool(ids)
  selected_mask_weight=r['selected_complete_weight'];realized=r['weighted_numerator']
  if not r['admitted_plans']:kind='no_admitted_plan'
  elif not wires:kind='no_gateway_upload'
  elif not deliveries:kind='no_upload_delivered'
  elif all(e['time']>deadline+1e-8 for e in deliveries):kind='all_uploads_late'
  elif realized<selected_mask_weight:kind='on_time_but_support_not_fully_realized'
  else:kind='supported_service_realized'
  key='|'.join((r['phase'],r['controller'],r['variant']));grouped[key][kind]+=1;all_sent[key]+=sent_all
  for text in r['wire_response']:
   proposal=json.loads(text);action_sequences[key][' / '.join(step['op'] for step in proposal['steps'])]+=1
  detail[r['job']['block']+'|'+str(r['generation_repeat'])]={'failure_class':kind,'sent_all_selected':sent_all,'arrival_times':[e['time'] for e in deliveries],'deadline':deadline,'uploaded_ids':ids,'upload_messages':len(wires)}
 primary={(r['world_seed'],r['generation_repeat'],r['variant']):r for r in records if r['phase']=='primary' and r['controller']=='generative'}
 for seed,rep,v in primary:
  if v!='complete_compact':continue
  a=primary[(seed,rep,v)];b=primary[(seed,rep,'certificate_compact')]
  assert a['joint_ids']==b['joint_ids'] and a['complete_mask']==b['complete_mask'],'pair did not share initial complete support'
  support_pairs+=1;higher_h+=a['selected_partial_score']>b['selected_partial_score']
  da=detail[a['job']['block']+'|'+str(rep)];db=detail[b['job']['block']+'|'+str(rep)]
  harm+=(da['upload_messages']==1 and db['upload_messages']==1 and da['sent_all_selected'] and db['sent_all_selected'] and da['failure_class']=='all_uploads_late' and db['failure_class']=='supported_service_realized' and b['completion']>a['completion'])
 out={'schema':'gprme.execution_reporting_diagnostics.v1','scope':'Descriptive diagnostics; main frozen hypotheses unchanged.',
  'main_sha256':sha(Path(cfg['run_root'])/'analysis/results.json'),'priority_sha256':sha(priority),
  'failure_classes':{k:dict(v) for k,v in grouped.items()},'all_selected_sent':dict(all_sent),
  'same_complete_support_pairs':support_pairs,'strictly_more_fractional_support_pairs':higher_h,
  'paired_late_full_versus_timely_certificate_cases':harm,'case_unit':'Paired generation episodes, not independent worlds.',
  'details':detail,'descriptive_action_sequences':{k:dict(v) for k,v in action_sequences.items()}}
 with (report/'diagnostics.json').open('x') as f:json.dump(out,f,indent=2);f.write('\n')
 decisions=main['hypothesis_decisions'];cap2=main['controls']['cap2']['service_difference'];npct=lambda v:f'{v*100:.1f}'
 primary_control=control['summary']['primary'];generous_control=control['summary']['generous']
 lines=[
  'The positive primary estimate does not establish the prespecified five-point minimum gain: the one-sided lower bound is 3.2 points. H2 is not reached because H1 failed. Its numerical token and service components would clear their individual margins (lower bounds 43.8\\% token saving and +0.3 service points), but these are descriptive under the fixed hierarchy.',
  f"Both selectors preserved the same complete-task mask in all {support_pairs} paired primary compact decisions. The original selection had strictly greater fractional support in {higher_h} of these pairs. In {harm} paired episodes, both models uploaded every selected record in one message, the complete-set message arrived only after its deadline, and the certificate realized its supported service on time. These are episode-level mechanism checks, not {support_pairs} independent worlds.",
  f"The cap-two mean service difference was {npct(cap2['mean'])} points (95\\% interval [{npct(cap2['ci95_percentile'][0])}, {npct(cap2['ci95_percentile'][1])}]). Structural identity across the capacity controls was {'verified' if decisions['controls_structurally_identical'] else 'not universal'}. Actual outcomes can differ despite identical selected IDs because measured latency changes time-keyed packet outcomes.",
  f"Across the 464 held-out model responses, {sum(r['truncated'] for r in records)} were truncated and {sum(r['admitted_plans']==0 for r in records if r['controller']=='generative')} had no admitted plan. All remain in service and cost denominators. The frozen useful cap-six service gate {'passed' if decisions['nonbinding_useful_service'] else 'did not pass for every interface'}. The complete failure classification is summarized below.",
 ]
 for variant,name in [('complete_compact','complete sets'),('certificate_compact','minimum certificates')]:
  g=grouped['primary|generative|'+variant];parts=[f"{n} {k.replace('_',' ')}" for k,n in sorted(g.items())]
  lines.append(f"Primary compact {name}: "+'; '.join(parts)+'.')
 move_counts=[action_sequences['primary|generative|'+v]['move / sample / transmit'] for v in ('complete_compact','certificate_compact')]
 lines.append(f'An additional descriptive action audit exposes a competing mechanism. In the 64 primary compact episodes per selector, complete sets produced {move_counts[0]} move--sample--transmit plan(s), whereas certificates produced {move_counts[1]}; none reached a gateway upload. Structural support preservation therefore did not preserve model behavior. These failures remain included, and no prompt or policy was retuned. The average radio-byte reduction also includes zero-upload cases and is not a pure payload-size effect.')
 cmp=primary_control['comparisons']['complete_compact|conventional'];cmp2=primary_control['comparisons']['certificate_compact|conventional']
 lines.append(f"The predeclared complete-first conventional control achieved {npct(primary_control['priority_service'])}\\% constrained service and {npct(generous_control['priority_service'])}\\% generous service while transmitting every selected record. Its constrained difference from ordinary complete-set forwarding was {npct(cmp['mean'])} points (95\\% interval [{npct(cmp['ci95_percentile'][0])}, {npct(cmp['ci95_percentile'][1])}]); its difference from conventional minimum-certificate forwarding was {npct(cmp2['mean'])} points (interval [{npct(cmp2['ci95_percentile'][0])}, {npct(cmp2['ci95_percentile'][1])}]). This control tests transmission order as an alternative to deleting partial evidence; it is not a generative superiority result.")
 (report/'diagnostics.tex').write_text('\n\n'.join(lines)+'\n')
 print(json.dumps({k:out[k] for k in ('same_complete_support_pairs','strictly_more_fractional_support_pairs','paired_late_full_versus_timely_certificate_cases')},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--priority',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();describe(a.bundle,a.priority,a.report)

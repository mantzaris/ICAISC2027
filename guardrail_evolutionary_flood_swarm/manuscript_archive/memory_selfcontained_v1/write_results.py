#!/usr/bin/env python3
"""Bind the original audited study and the complete, separately frozen extension."""
import argparse,hashlib,importlib.util,json,os
from pathlib import Path
from statistics import fmean
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[2]))
spec=importlib.util.spec_from_file_location('original_paper_results',ROOT/'manuscript/compact_selfcontained_v4/write_results.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
ARMS=('current','no_retrieval','greedy_coverage','evidence_sets')
NAMES={'current':'Current','no_retrieval':'No retrieval','greedy_coverage':'Greedy coverage','evidence_sets':'Evidence sets'}
EXTRA=('MemoryAbstractResults','MemoryResults','MemoryExerciseResults','MemoryTable','MemoryCostResults','MemoryConclusion')
read=old.read;sha=old.sha;require=old.require;ref=old.ref

def memory_macros(r,resource):
 summary=r['summary'];primary=next(x for x in r['contrasts'] if x['primary']);out={}
 e=summary['evidence_sets']['mean_completion'];g=summary['greedy_coverage']['mean_completion'];delta=primary['mean_difference']
 counts={k:sum(x['memory_audit']['counts'].get(k,0) for x in r['records']) for k in ('requests','observations','eligible_observations','candidate_pool_truncated','projection_trimmed','record_pressure','two_source_candidate_complete_views','two_source_final_complete_views','joint_complete_weight_advantage_opportunities','support_lost_at_token_projection')}
 gate=counts['joint_complete_weight_advantage_opportunities']>0
 out['MemoryAbstractResults']=f"Evidence sets achieved {e:.3f} mean completion versus {g:.3f} for greedy coverage (difference {delta:+.3f}); no retrieval scored highest at {summary['no_retrieval']['mean_completion']:.3f}, versus {summary['current']['mean_completion']:.3f} for current retrieval. "+('Some live contexts offered joint-selection opportunities; the performance evidence remains descriptive.' if gate else 'No live context offered a completed-weight advantage over greedy; structural selector capability must therefore be distinguished from demonstrated swarm benefit.')
 secondary={x['comparison'].removeprefix('evidence_sets minus '):x['mean_difference'] for x in r['contrasts']}
 out['MemoryResults']=f"All 72 primary episodes closed and were independently audited after the declared whole-block recovery. Evidence sets averaged {e:.3f} weighted completion, versus {g:.3f} for greedy coverage, {summary['current']['mean_completion']:.3f} for current retrieval and {summary['no_retrieval']['mean_completion']:.3f} for no retrieval (Table~\\ref{{tab:memory}}). The primary mean difference was {delta:+.3f}; its 18 paired world/repetition differences were positive/zero/negative in {primary['positive']}/{primary['zero']}/{primary['negative']} cases (Fig.~\\ref{{fig:memory}}). Secondary differences against current and no retrieval were {secondary['current']:+.3f} and {secondary['no_retrieval']:+.3f}. These realized contrasts include downstream generation and measured scheduling differences; they do not identify a population effect."
 rows=[r'\begin{tabular}{lrrrrr}',r'\toprule Arm & $C$ & req. & eligible/obs. & \shortstack{2-source\\views} & \shortstack{2-source\\completed/issued} \\',r'\midrule']
 for arm in ARMS:
  v=summary[arm];c=v['memory_counts'];rows.append(f"{NAMES[arm]} & {v['mean_completion']:.3f} & {v['requests']:,} & {c.get('eligible_observations',0)}/{c.get('observations',0)} & {c.get('two_source_final_complete_views',0)} & {v['completed_two_source_tasks']}/{sum(x['issued_by_required_sources']['2'] for x in r['records'] if x['condition']==arm)} "+r'\\')
 rows+=[r'\bottomrule',r'\end{tabular}'];out['MemoryTable']='\n'.join(rows)
 static=r['static_diagnostic']['rows'];cases=sorted(set(x['case'] for x in static));diff=[]
 for case in cases:
  a={x['arm']:x for x in static if x['case']==case};diff.append(a['evidence_sets']['complete_task_weight']-a['greedy_coverage']['complete_task_weight'])
 require(min(diff)>=0,'joint objective below greedy in synthetic suite')
 syntmeans={arm:fmean(x['complete_task_weight'] for x in static if x['arm']==arm) for arm in ARMS}
 out['MemoryExerciseResults']=f"Across the {counts['requests']:,} requests in 72 primary episodes, there were {counts['two_source_candidate_complete_views']} candidate and {counts['two_source_final_complete_views']} final complete two-source task views, {counts['record_pressure']} views with more than eight candidates, {counts['candidate_pool_truncated']} truncated candidate pools and {counts['projection_trimmed']} token-trimmed contexts; {counts['support_lost_at_token_projection']} complete-support instances were lost during projection. The oracle found {counts['joint_complete_weight_advantage_opportunities']} live contexts where the joint completed-weight objective could outperform greedy on the same pool, including {summary['evidence_sets']['memory_counts'].get('joint_complete_weight_advantage_opportunities',0)} in the evidence-set arm. "
 if not gate:out['MemoryExerciseResults']+='The prospectively declared exercise gate therefore remains unmet: any live score difference cannot demonstrate the intended complete-set preservation mechanism. '
 else:out['MemoryExerciseResults']+='This establishes exercise opportunity; it does not by itself attribute the episode score difference to that opportunity. '
 out['MemoryExerciseResults']+=f"In the separate 128 synthetic views, the exact selector matched its independent bounded-pool oracle in every case and exceeded greedy completed weight in {sum(x>0 for x in diff)} cases (mean difference {fmean(diff):.3f} weight units). Mean structural completed weights for current/no retrieval/greedy/evidence sets were "+'/'.join(f'{syntmeans[arm]:.3f}' for arm in ARMS)+'. Budgets use different frozen cases, not matched budget interventions. These static diagnostics establish implementation capability under constructed scarcity, not live resilience or model reasoning.'
 energy=(f"{resource['gpu_energy_joules']/1e6:.3f} MJ of measured GPU-board energy over {resource['physical_attempts']} allocation windows" if resource['gpu_energy_joules'] is not None else f"{resource['known_gpu_energy_joules']/1e6:.3f} MJ over {resource['energy_windows_available']} measured windows; {resource['energy_windows_unavailable']} lack energy, so no total is claimed")
 out['MemoryCostResults']=f"The extension required no training and used {resource['model_requests']:,} actual model calls, {resource['gpu_allocation_seconds']/3600:.3f} GPU allocation hours and {energy}. These totals include all three superseded completions and the failed partial attempt. Its complete retained run inventory was {resource['primary_bytes']/2**30:.3f} GiB, excluding shared weights/environment, earlier evidence and later report/backup copies. Mean prompt tokens for current/no retrieval/greedy/evidence sets were "+'/'.join(f"{resource['by_arm'][arm]['mean_prompt_tokens']:.1f}" for arm in ARMS)+'. Mean queue-inclusive request times were '+ '/'.join(f"{resource['by_arm'][arm]['mean_queue_seconds']:.2f}" for arm in ARMS)+' s. The evidence-set arm spent '+f"{resource['by_arm']['evidence_sets']['selector_wall_seconds_total']:.3f}"+' s total in selection, receipt creation and final projection; this elapsed timing is not an isolated optimizer benchmark. Host electricity and loaded-server idle outside collectors remain unmeasured.'
 out['MemoryConclusion']=f"The training-free memory extension measured evidence sets minus greedy at {delta:+.3f} completion on six fresh worlds with three generation repetitions. No retrieval had the highest mean ({summary['no_retrieval']['mean_completion']:.3f}); current retrieval included {summary['current']['memory_counts']['observations']-summary['current']['memory_counts']['eligible_observations']:,}/{summary['current']['memory_counts']['observations']:,} observation occurrences ineligible for any currently known task. This supports investigating retrieval content and timing, but the joint removal of observations, assertions and sent history does not identify which component caused the improvement. "+('Complete-support opportunities occurred, but the limited fixed-policy comparison does not establish general superiority. ' if gate else 'No live opportunity distinguished their completed-weight objectives, so the study does not demonstrate a novel joint-set benefit in executed swarms. ')+'The synthetic oracle checks cannot substitute for that live evidence. '
 require(set(out)==set(EXTRA),'missing extension macro');return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--results');p.add_argument('--resources');p.add_argument('--figures');p.add_argument('--memory-results');p.add_argument('--memory-resources');p.add_argument('--memory-figures');p.add_argument('--out',required=True);p.add_argument('--preview',action='store_true');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 if a.preview:
  require(not any((a.results,a.resources,a.figures,a.memory_results,a.memory_resources,a.memory_figures)),'preview cannot consume results')
  values={k:r'\textit{Pending: complete audited results required.}' for k in old.MACROS+list(EXTRA)};ready=False;provenance={'status':'incomplete_layout_preview','actual_experimental_results_loaded':False}
 else:
  require(all((a.results,a.resources,a.figures,a.memory_results,a.memory_resources,a.memory_figures)),'both closed studies and figures required')
  r=read(a.results);resource=read(a.resources);f=read(Path(a.figures)/'figure_manifest.json');old.validate(r,resource,f)
  require(resource['results']['sha256']==sha(a.results),'original resource binding differs');old.checked(resource['results']);old.checked(r['study_completion']);descriptor=old.checked(r['original_descriptor_audit']['reference']);values=old.macros(r,resource,descriptor)
  values['CompactMechanismResults']=values['CompactMechanismResults'].replace('Figure~\\ref{fig:mechanism}', 'Figure~\\ref{fig:mechanism}(c)')
  # The abstract preserves the primary old contrast without duplicating the full census.
  table={x['method']:x['mean_completion'] for x in r['summary']['core_table']}
  values['CompactAbstractResults']=f"Core mean completion was {table['FULL']:.3f} for GPR-ME, {table['ORDINARY_QD']:.3f} for ordinary QD, {table['CLASSICAL']:.3f} for classical and {table['MAPPO']:.3f} for MAPPO."
  spec=importlib.util.spec_from_file_location('memory_report_validation',ROOT/'analysis/report_memory_study_v1.py');report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report);m=report.validate(a.memory_results);mr=read(a.memory_resources);mf=read(Path(a.memory_figures)/'figure_manifest.json')
  require(mf['original_results']['sha256']==sha(a.results),'combined figure uses different original results')
  require(mr['status']=='closed_memory_evidence_census_verified' and mr['results']['sha256']==sha(a.memory_results) and mf['source_result_sha256']==sha(a.memory_results),'extension evidence binding differs')
  for directory,manifest in [(Path(a.figures),f),(Path(a.memory_figures),mf)]:
   for item in manifest['figures']:
    for ext in ('pdf','png'):require(sha(directory/(item['name']+'.'+ext))==item[ext+'_sha256'],'figure changed')
  values.update(memory_macros(m,mr));ready=True
  provenance={'status':'both_audited_studies_inserted_pending_pdf_review','original_results':ref(a.results),'original_resources':ref(a.resources),'original_figures':ref(Path(a.figures)/'figure_manifest.json'),'memory_results':ref(a.memory_results),'memory_resources':ref(a.memory_resources),'memory_figures':ref(Path(a.memory_figures)/'figure_manifest.json'),'original_evaluation_rows':148,'memory_live_episodes':72,'synthetic_static_cases':128,'confirmatory':False}
 text='% Generated only from closed audited studies, or explicit pending preview.\n'+('\\CompactReadytrue\n' if ready else '\\CompactReadyfalse\n')+'\n'.join('\\newcommand{\\'+k+'}{'+v+'}' for k,v in values.items())+'\n'
 (out/'results.tex').write_text(text);provenance.update(generator_sha256=sha(__file__),generated_tex_sha256=sha(out/'results.tex'));(out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n');print(json.dumps(provenance))
if __name__=='__main__':main()

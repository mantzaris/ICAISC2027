#!/usr/bin/env python3
"""Insert only complete audited compact results; explicit pending layout mode."""
import argparse,hashlib,json,math,os
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import fmean
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[2]))
NAMES={'FULL':'GPR-ME','ORDINARY_QD':'ordinary QD','SCALAR_EVOLUTION':'scalar (fixed $\\lambda$)','FIXED_LLM':'fixed LLM','CLASSICAL':'classical','MAPPO':'MAPPO 360k'}
MACROS=['CompactAbstractResults','CompactSearchResults','CompactCoreResults','CompactCoreTable','CompactMechanismResults','CompactTransferResults','CompactCostResults','CompactConclusion']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def require(v,m):
 if not v:raise ValueError(m)
def ref(p):return {'path':str(Path(p).resolve()),'sha256':sha(p)}
def checked(r):
 require(sha(r['path'])==r['sha256'],'changed evidence '+r['path']);return read(r['path'])
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def tex(s):
 return str(s).replace('\\',r'\textbackslash{}').replace('_',r'\_').replace('%',r'\%').replace('&',r'\&').replace('#',r'\#')
def number(x,d=3):
 require(isinstance(x,(int,float)) and math.isfinite(x),'nonfinite result');return f'{x:.{d}f}'
def signed(x):return f'{x:+.3f}'
def mean(rows):
 require(rows and all(r['completion'] is not None for r in rows),'cannot impute a missing outcome')
 return float(sum((Fraction(int(r['weighted_numerator']),int(r['weighted_denominator'])) for r in rows),Fraction())/len(rows))
def validate(result,resource,figures):
 require(result.get('status')=='all_scoped_rows_independently_audited_and_descriptively_analyzed' and result.get('confirmatory') is False,'complete actual compact analysis required')
 require(result['evaluation_rows']==148 and result['executed_evaluation_episodes']==145 and result['data_unavailable_rows']==3,'fixed coverage changed')
 counts=Counter(r['phase'] for r in result['records']);require({k:v for k,v in counts.items() if k!='validation'}=={'test':80,'mechanism':16,'scaling':24,'native':16,'transfer':12},'phase census changed')
 require(counts['validation']==result['validation_rows'] and 24<=counts['validation']<=48,'validation coverage changed')
 missing=[r for r in result['records'] if r['completion'] is None];require(len(missing)==3 and all(r['status']=='data_unavailable' and r['world_id']=='transfer-ext-cumberland-2010' for r in missing),'missing rows changed')
 require(resource['status']=='closed_energy_and_storage_census_verified' and resource['actual_new_model_calls']==0,'resource audit required')
 require(figures['source_result_sha256']==hashlib.sha256(canonical(result).encode()).hexdigest(),'figure data differ from manuscript data')
 require(len(figures['figures'])==5 and len(result['searches'])==6,'five figures and six searches required')
 for r in result['records']:
  if r['completion'] is None:continue
  require(0<=r['completion']<=1 and r['status'] in ('completed','policy_failed'),'invalid or omitted policy outcome')
  require(abs(r['completion']-r['weighted_numerator']/r['weighted_denominator'])<1e-12,'score arithmetic changed')

def macros(result,resource,descriptor):
 table=result['summary']['core_table'];contrasts=result['summary']['paired_contrasts'];records=result['records'];by={r['method']:r for r in table}
 require([r['method'] for r in table]==list(NAMES),'method order differs')
 out={};difference={r['comparison'].removeprefix('FULL minus '):r['mean_difference'] for r in contrasts}
 out['CompactAbstractResults']=f"Across the eight core worlds, mean weighted completion was {number(by['FULL']['mean_completion'])} for GPR-ME and {number(by['ORDINARY_QD']['mean_completion'])} for ordinary QD (paired mean difference {signed(difference['ORDINARY_QD'])}). Classical and lightly trained MAPPO achieved {number(by['CLASSICAL']['mean_completion'])} and {number(by['MAPPO']['mean_completion'])}, respectively. All 148 declared evaluation rows are accounted for: 145 executed episodes and three unavailable-data rows."
 runs=result['searches'];valid=sum(h['status']=='evaluated' for s in runs for h in s['history']);statuses=Counter(h['status'] for s in runs for h in s['history']);unique=len({h['genome_sha256'] for s in runs for h in s['history'] if 'genome_sha256' in h})
 retained=[]
 for m in list(NAMES)[:3]:
  v=[s for s in runs if s['method']==m];require(len(v)==2,'two search cohorts required');retained.append(f"{NAMES[m]} {v[0]['occupied']}/{v[1]['occupied']}")
 edge=descriptor['empirical_edge_reconstruction'];edge_text=('The original six-bin pilot collapsed on '+', '.join(tex(a) for a in edge['collapsed_axes'])+'; it did not qualify the original archive.') if edge['status']=='descriptor_edges_collapsed' else 'The original six-bin pilot produced strictly ordered empirical edges under its declared rule.'
 out['CompactSearchResults']=f"All 36 proposal attempts closed; {valid} executed candidate panels, producing {unique} distinct genome hashes across the six runs. Remaining outcomes were retained as " + (', '.join(f'{tex(k)} ({v})' for k,v in sorted(statuses.items()) if k!='evaluated') or 'none') + '. Retained archive cells or scalar members in cohorts 1/2 were '+ '; '.join(retained)+f". Selection executed {result['validation_rows']} ordinary validation episodes and froze all six searched policies. "+edge_text+' The separately predeclared four-cell grid remained unchanged (Fig.~\\ref{fig:search}). Sparse occupancy is an outcome, not repaired by extra proposals.'
 evaluated=[h for run in runs for h in run['history'] if h['status']=='evaluated']
 out['CompactSearchResults']+=' Across evaluated candidates, charged occupancy was approximately '+number(fmean(h['rho'] for h in evaluated))+', recovery ranged from '+number(min(h['recovery'] for h in evaluated))+' to '+number(max(h['recovery'] for h in evaluated))+', and the maximum switch coordinate was '+number(max(h['switch'] for h in evaluated))+'.'
 if all(run['occupied']==1 for run in runs if run['method'] in ('FULL','ORDINARY_QD')):
  out['CompactSearchResults']+=' Both QD methods retained one cell in each cohort: this grid did not separate candidates by recovery or switching, so the study does not demonstrate useful recovery-guided illumination.'
 out['CompactCoreResults']='Table~\\ref{tab:core} and Fig.~\\ref{fig:core} include every registered core policy and world. GPR-ME mean completion was '+number(by['FULL']['mean_completion'])+'. Its paired mean differences were '+', '.join(signed(difference[m])+' against '+NAMES[m] for m in list(NAMES)[1:])+'. The observed world differences against ordinary QD ranged from '+signed(contrasts[0]['observed_min'])+' to '+signed(contrasts[0]['observed_max'])+'. These ranges describe this matrix and do not measure sampling uncertainty. Across all executed evaluation episodes, '+str(sum(r.get('structural_violations',0) for r in records if r['phase']!='validation'))+' structural violations were recorded.'
 rows=[r'\begin{tabular}{lrrrrr}',r'\toprule Method & $n_p/n_e$ & $C$ & $\Delta$ & req. & GPU(s) \\',r'\midrule']
 for r in table:
  m=r['method'];rows.append(f"{NAMES[m]} & {r['cohorts']}/{r['episodes']} & {number(r['mean_completion'])} & "+('--' if m=='FULL' else signed(difference[m]))+f" & {number(r['mean_requests'],1)} & {number(r['mean_gpu_seconds'],1)} "+r'\\')
 rows += [r'\bottomrule',r'\end{tabular}'];out['CompactCoreTable']='\n'.join(rows)
 mech=[r for r in records if r['phase']=='mechanism'];base=mean([r for r in mech if r['condition']=='base']);descriptions=[]
 for arm,label,key in [('replication_disabled','replication','spawn_disabled'),('private_memory_disabled','private-memory retrieval','private_memory_views_removed'),('role_changes_disabled','role changes','role_change_disabled')]:
  rr=[r for r in mech if r['condition']==arm];require(len(rr)==4,'mechanism row missing');exercised=sum(r['mechanism_counts'].get(key,0)>0 for r in rr);descriptions.append(f"removing {label}: mean {number(mean(rr))}, change {signed(mean(rr)-base)}, recorded removal in {exercised}/4 worlds")
 out['CompactMechanismResults']=f"The ordinary first-cohort condition averaged {number(base)} completion. "+'; '.join(descriptions)+'. Figure~\\ref{fig:mechanism} retains every paired world. Changes also include downstream differences in generated plans and inference scheduling; there is no repeated-generation estimate of an isolated population mechanism effect.'
 if all(not r['mechanism_counts'].get('spawn_disabled',0) and not r['mechanism_counts'].get('role_change_disabled',0) for r in mech):
  out['CompactMechanismResults']+=' Neither replication nor role-change removal was exercised; their observed paired differences cannot be attributed to blocked actions.'
 scale=[r for r in records if r['phase']=='scaling'];sc=[]
 for m in ('FULL','FIXED_LLM','CLASSICAL'):
  sc.append(NAMES[m]+': '+ '/'.join(number(mean([r for r in scale if r['method']==m and r['bodies']==n])) for n in (16,24)))
 native=[r for r in records if r['phase']=='native'];na=[]
 for engine,label in [('motor_bounded_vmas_v3','VMAS'),('host_removal_gazebo_v4','Gazebo')]:
  a=mean([r for r in native if r['engine']==engine and r['method']=='FULL']);b=mean([r for r in native if r['engine']==engine and r['method']=='ORDINARY_QD']);na.append(f'{label}: {number(a)}/{number(b)} (difference {signed(a-b)})')
 transfer=[r for r in records if r['phase']=='transfer' and r['completion'] is not None];tr=[NAMES[m]+': '+number(mean([r for r in transfer if r['method']==m])) for m in ('FULL','FIXED_LLM','CLASSICAL')]
 out['CompactTransferResults']='Mean completion at 16/24 bodies was '+ '; '.join(sc)+'. In native ordinary episodes, GPR-ME/ordinary-QD means were '+ '; '.join(na)+'. Across the three available gauge events, conditional means were '+ '; '.join(tr)+'. Coverage remained three of four preselected events; Cumberland is explicitly unscored (Fig.~\\ref{fig:transfer}). Differences across these scopes do not establish simulator equivalence or field transfer.'
 legacy=result['closed_prior_development_costs']['totals'];pilot=result['original_descriptor_audit']['physical_costs'];train=result['retained_prior_training'];energy=resource['gpu_energy_joules_all_windows']
 e=(number(energy/1e6,3)+' MJ over all '+str(resource['gpu_windows'])+' metered windows') if energy is not None else (number(resource['gpu_energy_joules_known_windows']/1e6,3)+' MJ over '+str(resource['energy_windows_available'])+' available windows; '+str(resource['energy_windows_unavailable'])+' windows lack energy, so no full-energy total is claimed')
 out['CompactCostResults']=f"The compact searches, selection and evaluation used {resource['compact_model_requests']:,} actual model calls and {number(resource['compact_gpu_allocation_seconds']/3600,3)} GPU allocation hours. Board energy was {e}. The closed compact primary inventory was {number(resource['primary_inventory_bytes']/1024**3,3)} GiB in {resource['primary_inventory_files']:,} files, excluding model/environment caches, prior evidence, later manuscript and backup copies. Earlier closed development used {legacy['physical_model_calls']:,} calls and {number(legacy['allocated_gpu_seconds']/3600,3)} allocation hours; the original descriptor pilot added {pilot['requests']:,} calls and {number(pilot['gpu_seconds']/3600,3)} hours. Stopped MAPPO training used {train['total_completed_transitions']:,} transitions and {number(train['total_training_cpu_seconds']/3600,3)} training CPU hours. These historical costs are not hidden by the smaller selected budget. Host electricity and server idle outside collectors are unmeasured."
 out['CompactConclusion']='The reduced experiment measured a GPR-ME-minus-ordinary-QD mean difference of '+signed(difference['ORDINARY_QD'])+' on its eight core worlds. This establishes the small realized contrast only; single-cell occupancy provides no demonstrated recovery-guided illumination or population performance advantage. Executed removals, native sensitivity and incomplete gauge coverage delimit what the implementation supports. '
 require(set(out)==set(MACROS),'missing result paragraph');return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--results');p.add_argument('--resources');p.add_argument('--figures');p.add_argument('--out',required=True);p.add_argument('--preview',action='store_true');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 if a.preview:
  require(not any([a.results,a.resources,a.figures]),'preview cannot consume or mix measured results')
  values={k:r'\textit{Pending: complete audited experimental results are required.}' for k in MACROS};values['CompactCoreTable']=r'\begin{tabular}{lc}\toprule Method & Measured result \\\midrule GPR-ME & Pending \\Ordinary QD & Pending \\Scalar & Pending \\Fixed LLM & Pending \\Classical & Pending \\MAPPO 360k & Pending \\\bottomrule\end{tabular}'
  provenance={'status':'incomplete_layout_preview','actual_experimental_results_loaded':False,'generator_sha256':sha(__file__)};ready=False
 else:
  require(all([a.results,a.resources,a.figures]),'results, resource audit and figures required')
  result=read(a.results);resources=read(a.resources);fdir=Path(a.figures);figures=read(fdir/'figure_manifest.json');validate(result,resources,figures)
  require(resources['results']['sha256']==sha(a.results),'resource census binds different results');checked(resources['results']);checked(result['study_completion'])
  for item in figures['figures']:
   for ext in ('pdf','png'):require(sha(fdir/(item['name']+'.'+ext))==item[ext+'_sha256'],'figure artifact changed')
  descriptor=checked(result['original_descriptor_audit']['reference']);values=macros(result,resources,descriptor);ready=True
  provenance={'status':'complete_audited_results_inserted_pending_pdf_review','results':ref(a.results),'resource_census':ref(a.resources),'figures':ref(fdir/'figure_manifest.json'),'generator_sha256':sha(__file__),'original_descriptor':result['original_descriptor_audit']['reference'],'confirmed_scoped_evaluation_rows':148,'executed_episodes':145,'missing_rows':3,'confirmatory':False}
 text='% Generated from audited results only; preview mode has no numerical outcomes.\n'+('\\CompactReadytrue\n' if ready else '\\CompactReadyfalse\n')+'\n'.join('\\newcommand{\\'+k+'}{'+values[k]+'}' for k in MACROS)+'\n'
 with (out/'results.tex').open('x') as f:f.write(text)
 provenance['generated_tex_sha256']=sha(out/'results.tex');(out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n');print(json.dumps(provenance))
if __name__=='__main__':main()

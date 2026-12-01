#!/usr/bin/env python3
"""Render only independently audited, closed development evidence; no live progress score."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(name):
    p=ROOT/'data/manifests'/name;value=json.loads(p.read_text());inputs[str(p.relative_to(ROOT))]=sha(p);return value
inputs={}
v3=load('private_plan_v3_qualification_audit.json');v4=load('private_plan_v4_qualification_audit.json')
classical=load('classical_tuning_20261201T112129639235Z.json');classical_audit=load('classical_tuning_20261201T112129639235Z_audit.json')
mutations=[load(name) for name in ['mutation_v2_independent_audit.json','mutation_delta_v3_independent_audit.json','mutation_exploration_v4_independent_audit.json','mutation_target_v5_independent_audit.json']]
process=load('process_fidelity_v4_audit.json');latency=load('latency_kernel_v1_audit.json');gateway=load('gateway_503_v4_audit.json');panel=load('panel_integration_independent_audit.json');capacity=load('current_runtime_capacity_v4.json');native=load('native_adapter_validation_v3.json');native_audit=load('native_adapter_validation_v3_audit.json')
timing=load('timing_validation_v1_independent_audit.json')
timing_path=Path(timing['directory'])/'analysis.json'
if sha(timing_path)!=timing['analysis_sha256']:raise ValueError('closed timing analysis changed')
timing_analysis=json.loads(timing_path.read_text());inputs[str(timing_path.relative_to(ROOT))]=sha(timing_path)
if timing['screen_passed'] or timing['latency_calibrated_global'] or timing['actual_physical_calls']!=2147:raise ValueError('timing interpretation changed')
if timing_analysis['gates']!=timing['gates']:raise ValueError('timing gates disagree with independent audit')
for path,digest in timing['case_manifest_sha256'].items():
    if sha(ROOT/path)!=digest:raise ValueError('closed timing case manifest changed')
# The aggregate process audit has an explicit compact publication projection.
cases=process['publication_cases']
if len(cases)!=4 or sum(c['requests'] for c in cases)!=277:raise ValueError('expected fixed four-case process gate')
for index,audit in enumerate(mutations):
    if audit['diversity_gate_passed']!=(index==3) or audit['model_requests']!=24:raise ValueError('closed mutation interpretation changed')
    if 'directory' in audit and 'manifest_sha256' in audit and sha(Path(audit['directory'])/'manifest.json')!=audit['manifest_sha256']:raise ValueError('closed mutation manifest changed')
if (mutations[3]['families']['typed']['dispositions'].get('eligible'),mutations[3]['families']['typed']['unique_typed_execution_signatures'],mutations[3]['families']['text']['dispositions'].get('eligible'),mutations[3]['families']['text']['unique_eligible_genomes'])!=(10,4,9,9):raise ValueError('v5 pilot projection changed')
for item in v4['episodes']:
    directory=Path(item['directory'])
    if sha(directory/'manifest.json')!=item['manifest_sha256']:raise ValueError('closed qualification manifest changed')
if classical['episodes']!=288 or classical['model_requests']!=0:raise ValueError('common-bank tuning interpretation changed')
if sha(Path(classical['directory'])/'result.json')!=classical['result_sha256']:raise ValueError('tuning result changed')
panels={'qualification':[{'revision':revision,'seed':e['seed'],'completion':e['metrics']['completion'],'valid_tasks':e['metrics']['valid_tasks'],'requests':e['metrics']['model_requests']} for revision,doc in [('v3',v3),('v4',v4)] for e in doc['episodes']],
 'classical':classical['scores'],'typed_mutation':[{'revision':name,'attempts':a['families']['typed']['attempts'],'eligible':a['families']['typed']['dispositions'].get('eligible',0),'unique':a['families']['typed']['unique_typed_execution_signatures']} for name,a in zip(['v2','v3','v4','v5'],mutations)],'process':cases}
panelpath=ROOT/'data/manifests/fig_dev_continuation_panels.json';panelpath.write_text(json.dumps(panels,indent=2)+'\n')
text=r'''The two closed v4 qualification episodes completed 4/16 and 1/16 tasks
(weighted completion 6/28 and 3/28), using 92 and 88 actual model requests.
Both ran all 1,800 ticks with no structural violation, late plan, or infrastructure
error. V3 had completed no tasks on these same development seeds. V4 uses
symbolic validity labels mapped by the trusted compiler to 30/60/90 seconds;
it also changes prompting and shares a numerical stopped-speed correction.
This sequence is engineering development, not a controlled treatment estimate.
Six and eight accepted private reflections were later visible only to their
own agents; citation checks do not establish semantic entailment.

A real mutation--rollout--probe integration completed four ordinary episodes
and four 30-second continuations, with 394 physical calls including an identity
mutation. All eight task scores were zero. Thirty-two inherited pending entries
were reused without physical resubmission or double charging. Counterfactual
branches use physical or assigned causal availability; exact observed-parent
replay is a separate clock mode. One original N8 replay correctly failed a
context check after a one-tick polling discrepancy; a separately declared
observed-time bank reproduced the recorded continuation. Observational timing
must not suppress a response that a counterfactual surviving agent could use.

The four fresh direct/process cases in Fig.~\ref{fig:execution} have no
structural violations, but one realization per mode cannot establish
real-time equivalence. The controlled outage retained 64 injected HTTP503
responses and 32 real model forwards. It completed no tasks and exhausted
request budgets before the outage ended; post-outage recovery was not tested.

Six conventional configurations each ran all 48 common training worlds with
the exact shared token projection. The selected distance/priority controller
with neighbor-allocation spread 10 averaged 0.84747 weighted completion.
All 288 episodes consumed 3,007.771 CPU seconds (2,381.269 elapsed seconds),
plus separately metered setup. This training-panel selection is not the final
validation comparison. Full five-seed MAPPO training has started from one
immutable source bundle; its 10,008,000 joint-physics-transition target, learning-curve and
validation requirements are not yet complete. A six-candidate fixed-LLM tuning
factorial (two retrieval limits by three plan texts) is prepared but unlaunched:
144 disjoint development episodes need an explicit reserve of up to 13,824 calls.

Three closed 24-call mutation pilots failed the unchanged typed-diversity gate:
respectively 5, 4 and 4 of 12 typed attempts were eligible, with one distinct
executable typed change in each pilot. Text edits reached 7, 9 and 11 eligible
attempts, with 5, 7 and 10 unique children. Identities, cosmetic edits and invalid
proposals remain charged. Higher mutation sampling temperature did not remove
typed collapse. The fourth pilot, v5, passed with 10/12 eligible typed edits and
four executable variants; text edits yielded 9/12 eligible and nine unique children.
Its balanced target emitter controls which typed field is edited; each of four
nonidentity targets still produced only one distinct replacement, and both trigger
edits were identities. Target coverage is not model-discovered diversity. V5 also
corrects the public feedback digest to include only ordinary training summaries,
excluding provenance/probe hashes. The 19 eligible outputs represent 13 distinct
genomes; none has a runtime outcome yet. No descriptor edges, search performance
or service improvement is inferred; the three earlier failures remain closed.

A service-only supplement contributed 160 responses. The fixed empirical
latency fit contains all 340 compatible responses, with 57/203/40/40 samples
in four prompt-length buckets; the last 80 are synthetic saturation contexts.
Every body, dispatch intent, token total and source hash reconciles. Reused
contexts, caching and schema complexity limit transfer. The closed 12-world,
24-episode paired timing screen did not demonstrate completion equivalence:
calibrated minus measured-wall mean was $-0.00595$, with approximate 90\%
stratified paired-bootstrap interval $[-0.05357,0.04762]$, not contained in the required
$\pm0.02$ band. Request-count and late-plan gates passed. Only three worlds per
regime limit precision; failure to establish equivalence does not establish a
nonzero bias. All 2,147 calls remain charged, without automatic retesting.
Subsequent policy experiments use measured wall-clock timing; global calibration
remains false.

Revisioned native adapters passed all nine separately declared goal/turn/obstacle
checks. On two additional healthy development worlds, the same untuned
conventional controller completed 11/16 and 12/16 tasks in the reference,
12/16 and 14/16 in VMAS, and 12/16 and 9/16 in Gazebo. The VMAS commanded
motor force is bounded separately from native contact forces; Gazebo motor-force
compliance remains unmeasured. These two worlds do not establish method rankings
or the full fidelity gate. The acquired USGS replay blocks retain causal
missingness and event separation, but no held-out policy outcomes were inspected.
'''
(ROOT/'manuscript/continuation_checks.tex').write_text(text)
rows=[('V4 qualification',180,sum(e['metrics']['gpu_seconds'] for e in v4['episodes']),sum(e['metrics']['gpu_energy_joules'] for e in v4['episodes'])/1000,'4/16; 1/16'),('Four-world / four-probe',panel['total_model_requests_including_mutation'],panel['total_allocated_gpu_seconds'],panel['total_gpu_energy_joules']/1000,'all eight scores 0'),('Direct / process cases',sum(c['requests'] for c in cases),sum(c['gpu_seconds'] for c in cases),sum(c['gpu_energy_joules'] for c in cases)/1000,'4; 2; 4; 5 of 16'),('Controlled HTTP503',gateway['physical_model_requests'],gateway['gpu_seconds'],gateway['board_energy_joules']/1000,'0/16'),('Four mutation pilots',sum(a['model_requests'] for a in mutations),sum(a['allocated_gpu_seconds'] for a in mutations),sum(a['gpu_energy_joules'] for a in mutations)/1000,'3 fail; v5 passes'),('Paired timing screen',timing['actual_physical_calls'],timing['actual_gpu_seconds'],timing['actual_gpu_energy_joules']/1000,'equiv. not shown'),('Service supplement',160,latency['sources'][2]['allocated_gpu_seconds'],latency['sources'][2]['gpu_energy_joules']/1000,'no task execution')]
lines=[r'\begin{table}[t]',r'\caption{Selected closed development stages. Costs include rejected and identity outputs within each stage. The outage row has 96 HTTP attempts: 32 model forwards and 64 injected failures. Task entries are descriptive, use different stage definitions, and are not method-effect estimates. Earlier seven failed episodes, mixed 1,000 serving workload, v3 qualification and expiry diagnostics remain in the reproducibility archive. CPU conventional tuning and active MAPPO training are reported separately.}\label{tab:results}',r'\small',r'\setlength{\tabcolsep}{3pt}',r'\begin{tabularx}{\textwidth}{@{}X r r r l@{}}',r'\toprule',r'Stage & Model calls & GPU s & kJ & Task / gate result \\',r'\midrule']
for label,calls,gpu,kj,outcome in rows:lines.append(f'{label} & {calls} & {gpu:.1f} & {kj:.2f} & {outcome} '+r'\\')
lines += [r'\bottomrule',r'\end{tabularx}',r'\end{table}'];(ROOT/'manuscript/continuation_table.tex').write_text('\n'.join(lines)+'\n')
provenance={'status':'closed_development_evidence_only','confirmatory':False,'input_sha256':inputs,'panel_data':{'path':str(panelpath.relative_to(ROOT)),'sha256':sha(panelpath)},'writer_sha256':sha(__file__),'outputs':{str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'manuscript/continuation_checks.tex',ROOT/'manuscript/continuation_table.tex']},'limitations':['No confirmatory outcomes or active learning-curve performance used.','Training selection, repeated qualification worlds and single process realizations are explicitly distinct.','Historical all-zero integration and three typed-pilot failures remain; later work never rewrites old outcomes.','V5 target coverage is emitter-controlled and does not measure service improvement.','Completion equivalence was not demonstrated; subsequent policy experiments use measured wall-clock.']}
(ROOT/'manuscript/continuation_evidence_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
print('Closed continuation evidence regenerated; no model calls.')

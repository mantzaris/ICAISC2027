#!/usr/bin/env python3
"""Generate native manuscript table and final development evidence with provenance."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'data/manifests/local_pilot_analysis.json'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
data = json.loads(source.read_text())
if data.get('confirmatory') is not False or sha(Path(data['full_analysis_path'])) != data['full_analysis_sha256']:
    raise ValueError('final development audit missing or changed')
full = json.loads(Path(data['full_analysis_path']).read_text())
for entry in data['panel_data'].values():
    if sha(Path(entry['path'])) != entry['sha256']:
        raise ValueError('final panel data changed')
rows = data['practical_table']
if len({row['run_id'] for row in rows}) != len(rows):
    raise ValueError('duplicate practical-table run')
source_map = []
for row in full['episodes'] + full['mixed_runs']:
    location = Path(row['provenance']['directory'])
    if sha(location / 'manifest.json') != row['provenance']['manifest_sha256']:
        raise ValueError('final run manifest changed')
    manifest = json.loads((location / 'manifest.json').read_text())
    source_map.append({'display_id': row['display_id'], 'run_id': row['run_id'],
                       'runtime_source_manifest_sha256': row['runtime_source_manifest_sha256'],
                       'manifest_sha256': row['provenance']['manifest_sha256'],
                       'genome_file_sha256': row['provenance']['artifact_sha256'].get('genome.json'),
                       'source_commit': manifest.get('source_commit'),
                       'source_files': row['provenance']['source_sha256']})
lines = [r'\begin{table}[t]',
         r'\caption{Measured local development attempts, including failed behavior. E$N$-$i$ denotes a full $N$-body episode revision; M denotes a mixed-request workload. Source gives ten characters of the runtime-source manifest hash (full hashes retained). Admit. counts admitted plans; tasks are valid/issued. Mixed actor admissions and tasks are n/a. Request p95 includes client waiting, not valid-report delay. Allocation and board energy cover measured intervals only.}\label{tab:results}',
         r'\small', r'\setlength{\tabcolsep}{2.1pt}',
         r'\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}l l r r c r r@{\hspace{10pt}}r@{}}', r'\toprule',
         r'Run & Source & Calls & Admit. & Tasks & \shortstack{Req. p95\\(s)} & \shortstack{Alloc.\\(s)} & kJ \\', r'\midrule']
for row in rows:
    tasks = 'n/a' if row['valid_tasks'] is None else f"{row['valid_tasks']}/{row['issued_tasks']}"
    admitted = 'n/a' if row['admitted_plans'] is None else str(row['admitted_plans'])
    lines.append(f"{row['display_id']} & \\texttt{{{row['source_version']}}} & {row['requests']} & {admitted} & {tasks} & {row['request_end_to_end_p95_seconds']:.2f} & {row['observed_allocation_seconds']:.1f} & {row['board_counter_kj']:.2f} " + r'\\')
lines += [r'\bottomrule', r'\end{tabular*}', r'\end{table}']
(ROOT / 'manuscript/practical_development_table.tex').write_text('\n'.join(lines)+'\n')
episodes = full['episodes']
if len(episodes) != 7 or any(row['valid_tasks'] != 0 for row in episodes):
    raise ValueError('final episode interpretation changed; revise draft')
counts = sorted({row['body_count'] for row in episodes})
travel = {row['display_id']: sum(row['sampled_travel_distance_m'].values()) for row in episodes}
if counts != [8, 16, 24]: raise ValueError('representative sizes changed')
cost = data['observed_cost_all_included_attempts']
text = (f'The complete retained development set contains {len(episodes)} generative episodes at 8, 16, and 24 bodies, '
        'all with zero valid tasks. The first three eight-body interface revisions recorded no physical displacement; '
        f'later revisions include {travel["E8-3"]:.2f} m for E8-3 and {travel["E8-4"]:.2f} m for E8-4 '
        'of summed travel between recorded snapshots. These distances are lower bounds on integrated paths, '
        'and completed motion commands are not equivalent to physical coverage. '
        'Changing source versions and repeated development worlds preclude interpreting the rows as independent '
        'method replicates or a registered superiority test. Figure~\\ref{fig:execution} separates admissions, '
        'executed primitives, and rejection causes.\n\n'
        f'Table~\\ref{{tab:results}} retains all {sum(row["requests"] for row in rows):,} requests across the seven '
        f'episodes and two mixed workloads. Their disjoint observation intervals total '
        f'{cost["allocated_gpu_seconds"]:.3f} allocated GPU seconds and '
        f'{cost["device_energy_joules"]/1000:.3f} kJ of board energy. Unmeasured setup/idle intervals, '
        'future search, training, probes, and fidelity runs are not included. '
        'All live episodes use the same recorded version-2 pilot genome with limits of eight observations, '
        'eight tasks, and four received assertions per prompt; code and prompt revisions remain distinct.\n')
diagnostic_path = ROOT / 'data/manifests/final_prompt_diagnostic_audit.json'
diagnostic = json.loads(diagnostic_path.read_text())
if diagnostic['confirmatory'] is not False or diagnostic['provenance']['seconds_commit_precedes_episode'] <= 0:
    raise ValueError('prompt diagnostic scope/predeclaration changed')
for label in ['before', 'after']:
    case = diagnostic[label]
    directory = ROOT / case['episode']
    for name, expected in case['evidence_sha256'].items():
        if sha(directory / name) != expected:
            raise ValueError('prompt diagnostic evidence changed')
before, after = diagnostic['before'], diagnostic['after']
text += (f'\nThe final predeclared prompt-only diagnostic (E8-3 to E8-4) reduced late-plan rejections '
         f'from {before["late_plans"]}/96 to {after["late_plans"]}/96. Unknown-task references among request '
         f'primitives changed from {before["unknown_task_request_primitives"]}/{before["request_primitives"]} '
         f'to {after["unknown_task_request_primitives"]}/{after["request_primitives"]} '
         f'({100*before["unknown_task_reference_rate"]:.2f}\\% to {100*after["unknown_task_reference_rate"]:.2f}\\%), '
         'so that rate did not improve. Both episodes completed zero tasks. This single selected '
         'development case does not establish a causal ablation or improved service.\n')
(ROOT / 'manuscript/final_episode_checks.tex').write_text(text)
classical_path = ROOT / 'data/manifests/classical_feasibility_audit.json'
classical = json.loads(classical_path.read_text())
report_path = ROOT / 'data/manifests/classical_feasibility.json'
report = json.loads(report_path.read_text())
if classical.get('confirmatory') is not False or sha(report_path) != classical['input_report_sha256']:
    raise ValueError('classical development feasibility audit changed')
classical_rows = sorted(classical['rows'], key=lambda row: row['bodies'])
for row in classical_rows:
    if sha(Path(row['path']) / 'manifest.json') != row['manifest_sha256']:
        raise ValueError('classical feasibility run changed')
results = ', '.join(f'{row["valid_tasks"]}/{row["issued_tasks"]}' for row in classical_rows)
weighted = ', '.join(f'{row["completion"]:.3f}' for row in classical_rows)
text = (f'A separate untuned conventional-controller feasibility check completed {results} tasks at '
        f'8, 16, and 24 bodies, respectively (weighted completion {weighted}). It used the same three '
        'development worlds and explicit pilot memory, trigger, and message-priority constraints. '
        f'The batch took {report["batch_wall_seconds_this_invocation"]:.3f} CPU wall seconds and made no model requests. '
        'This demonstrates realized task opportunities under the common executor. It is not a tuned or '
        'budget-equivalent generative comparison: conventional decisions retain their actual cheap latency '
        'and are not charged model-request caps. Neither these checks nor the generative failures test H3.\n')
(ROOT / 'manuscript/classical_feasibility_checks.tex').write_text(text)
provenance = {'status': 'final_development_only', 'source': str(source.relative_to(ROOT)),
              'source_sha256': sha(source), 'full_analysis_sha256': data['full_analysis_sha256'],
              'practical_table': rows, 'exact_run_source_map': source_map,
              'prompt_diagnostic_audit_sha256': sha(diagnostic_path),
              'classical_audit_sha256': sha(classical_path),
              'classical_report_sha256': sha(report_path),
              'outputs': ['manuscript/practical_development_table.tex', 'manuscript/final_episode_checks.tex',
                          'manuscript/classical_feasibility_checks.tex']}
(ROOT / 'manuscript/final_development_evidence_provenance.json').write_text(json.dumps(provenance, indent=2)+'\n')

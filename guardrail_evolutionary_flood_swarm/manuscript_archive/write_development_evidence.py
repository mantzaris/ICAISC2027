#!/usr/bin/env python3
"""Generate supplemental development-bound facts from checked source evidence."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'data/manifests/temporal_layout_checks.json'
data = json.loads(source.read_text())
if data['status'] != 'additional_development_bound_correctness_only':
    raise ValueError('unexpected development temporal evidence status')
for relative, expected in data['source_sha256'].items():
    if hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != expected:
        raise ValueError('stale development bound evidence: ' + relative)
cases = data['cases']
tasks = [task for case in cases for task in case['tasks']]
if len(cases) != data['layouts'] * data['realizations_per_layout'] or len(tasks) != data['task_checks']:
    raise ValueError('development bound count mismatch')
if not data['all_oracle_comparisons_match'] or not all(all(task[key] for key in ['oracle_matches', 'permutation_duplicate_invariant', 'contact_removal_monotone']) for task in tasks):
    raise ValueError('development bound check failed; revise manuscript interpretation')
contacts = sum(case['contact_count'] for case in cases)
text = (f'A separate development check uses {len(cases)} prescribed-trajectory temporal graphs '
        f'({data["layouts"]} synthetic layouts with {data["realizations_per_layout"]} realizations each), '
        f'containing {contacts:,} directed contacts. An independently constructed time-expanded '
        f'graph oracle agrees with the implementation on all {len(tasks)} task checks; '
        'duplicate/permutation invariance and contact-removal monotonicity also pass. '
        'These checks contain no controller rollout, language-model call, or completion score $C$. '
        'They do not supply the registered fixed-mobility method comparison or physical-fidelity evidence.\n')
(ROOT / 'manuscript/development_checks.tex').write_text(text)
provenance = {'status': data['status'], 'source': str(source.relative_to(ROOT)),
              'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'source_code_sha256': data['source_sha256'],
              'aggregations': {'graphs': 'len(cases)', 'task_checks': 'sum len(cases[].tasks)',
                               'contacts': 'sum cases[].contact_count'},
              'outputs': ['manuscript/development_checks.tex']}
(ROOT / 'manuscript/development_evidence_provenance.json').write_text(json.dumps(provenance, indent=2) + '\n')

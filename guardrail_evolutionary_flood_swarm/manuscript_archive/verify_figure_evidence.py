#!/usr/bin/env python3
"""Fail a manuscript build when plotted evidence, code, or exported figures drift."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
checked = {}

def check(path, expected):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f'stale figure evidence: {path}')
    checked[str(path.relative_to(ROOT))] = actual

conceptual_path = ROOT / 'figures/fig01_provenance.json'
conceptual = json.loads(conceptual_path.read_text())
if conceptual['measured_results'] is not False:
    raise ValueError('conceptual figure scope changed')
check(conceptual['source'], conceptual['source_sha256'])
for name, digest in conceptual['sha256'].items():
    check(ROOT / 'figures' / name, digest)
check(conceptual_path, hashlib.sha256(conceptual_path.read_bytes()).hexdigest())
for name in ('theory', 'serving', 'continuation'):
    path = ROOT / f'figures/fig_dev_{name}_provenance.json'
    data = json.loads(path.read_text())
    if data['confirmatory'] is not False or data['minimum_font_points'] < 8:
        raise ValueError('figure scope or native readability changed')
    for output, digest in data['outputs'].items():
        check(output, digest)
    for source, digest in data.get('input_sha256', {}).items():
        check(source, digest)
    if 'analysis_path' in data:
        check(data['analysis_path'], data['analysis_sha256'])
    panels = data['panel_data']
    if 'path' in panels:
        check(panels['path'], panels['sha256'])
    else:
        for panel in panels.values():
            check(panel['path'], panel['sha256'])
    plot = data.get('plot_path') or ('analysis/plot_development_theory.py' if name == 'theory' else 'analysis/plot_development_results.py')
    check(plot, data['plot_source_sha256'])
    check(path, hashlib.sha256(path.read_bytes()).hexdigest())
report = {'status': 'verified_current_figure_sources_and_exports',
          'confirmatory': False, 'checked_sha256': checked}
(ROOT / 'manuscript/figure_evidence_checks.json').write_text(json.dumps(report, indent=2)+'\n')
print(f'Figure evidence: {len(checked)} artifacts verified')

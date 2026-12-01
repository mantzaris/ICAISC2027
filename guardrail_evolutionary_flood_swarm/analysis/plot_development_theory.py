#!/usr/bin/env python3
"""Native LNCS-width bounded-check figure from retained actual manifests only."""
import argparse
import hashlib
import json
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
COLORS = ('#0072B2', '#D55E00', '#009E73')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def finish(fig, prefix, evidence, caption, source=None):
    prefix.parent.mkdir(parents=True, exist_ok=True)
    outputs = {}
    for extension in ('pdf', 'svg', 'png'):
        path = prefix.with_suffix('.'+extension)
        metadata = {'CreationDate': None, 'ModDate': None} if extension == 'pdf' else ({'Date': None} if extension == 'svg' else {'Software': 'GPR-ME development evidence'})
        fig.savefig(path, dpi=400, facecolor='white', metadata=metadata)
        outputs[str(path.resolve())] = digest(path)
    evidence.update(plot_source_sha256=digest(source or __file__), outputs=outputs, caption=caption,
                    figure_size_inches=list(fig.get_size_inches()), minimum_font_points=8)
    prefix.with_name(prefix.name+'_provenance.json').write_text(json.dumps(evidence, indent=2, sort_keys=True)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--theory', type=Path, default=PROJECT/'data/manifests/theory_checks.json')
    parser.add_argument('--layouts', type=Path, default=PROJECT/'data/manifests/temporal_layout_checks.json')
    parser.add_argument('--prefix', type=Path, default=PROJECT/'figures/fig_dev_theory')
    args = parser.parse_args()
    theory, layouts = json.loads(args.theory.read_text()), json.loads(args.layouts.read_text())
    if theory['status'] != 'bounded_correctness_checks_only' or layouts['status'] != 'additional_development_bound_correctness_only':
        raise ValueError('bounded development manifests required')
    if not all(c['oracle_matches'] for c in theory['temporal_cases']) or not layouts['all_oracle_comparisons_match']:
        raise ValueError('oracle mismatch must be investigated before plotting this verification figure')
    os.environ['MPLCONFIGDIR'] = str(PROJECT/'cache/matplotlib')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.titlesize': 8.5,
                         'axes.labelsize': 8, 'legend.fontsize': 8, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
                         'pdf.fonttype': 42, 'ps.fonttype': 42, 'svg.fonttype': 'none', 'svg.hashsalt': 'gprme-dev-theory',
                         'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.alpha': .15,
                         'axes.axisbelow': True})
    fig, axes = plt.subplots(2, 2, figsize=(4.8, 3.75))
    fig.subplots_adjust(left=.12, right=.98, bottom=.13, top=.91, hspace=.68, wspace=.4)
    fig.suptitle('Development: bounded implementation checks', fontsize=9, fontweight='bold', y=.99)
    ax = axes[0, 0]; explorer = theory['credit_explorer']
    ax.bar([r['credits'] for r in explorer], [r['states'] for r in explorer], color=COLORS[0], width=.65)
    ax.set_yscale('log'); ax.set_ylim(5, 90000)
    ax.set_xticks([r['credits'] for r in explorer]); ax.set_xlabel('Credit supply B'); ax.set_ylabel('Reachable states')
    ax.set_title('A  Conserved-credit model', loc='left')
    for r in explorer: ax.text(r['credits'], r['states']*1.18, f"{r['states']:,}", ha='center', fontsize=8)
    ax = axes[0, 1]; counterexample = theory['timeout_refund_mutant']['counterexample']
    charged = [sum(state[0] != 'F' for state in step['state']) for step in counterexample]
    live = [sum(state[2] for state in step['state']) for step in counterexample]
    x = list(range(len(counterexample)))
    ax.plot(x, charged, 'o-', color=COLORS[0], label='Charged', linewidth=1)
    ax.plot(x, live, 's--', color=COLORS[1], label='Live', linewidth=1, markerfacecolor='white')
    ax.set_xticks(x, ['Reserve', 'Launch', 'Timeout'], rotation=20, ha='right')
    ax.set_yticks([0, 1]); ax.set_ylim(-.1, 1.3); ax.set_ylabel('Credits / live agents')
    ax.legend(loc='upper center', bbox_to_anchor=(.5, 1.0), ncol=2, frameon=False,
              handlelength=.8, handletextpad=.3, columnspacing=.5)
    ax.set_ylim(-.1, 1.55)
    ax.set_title('B  Unsafe refund trace', loc='left')
    ax = axes[1, 0]; cases = theory['temporal_cases']; x = list(range(1, len(cases)+1))
    ax.scatter([i-.12 for i in x], [len(c['reachable_sensors']) for c in cases], color=COLORS[0], s=14, marker='o', label='Reachable')
    ax.scatter([i+.12 for i in x], [c['required_sources'] for c in cases], color=COLORS[1], s=14, marker='x', label='Required')
    ax.set_xticks([1, 6, 12]); ax.set_yticks([0, 1, 2]); ax.set_ylim(-.15, 2.75)
    ax.set_xlabel('Named fixture index'); ax.set_ylabel('Distinct sensors')
    ax.legend(loc='upper left', frameon=False, ncol=2, handlelength=.7,
              handletextpad=.2, columnspacing=.5, borderaxespad=0)
    ax.set_title('C  Twelve temporal fixtures', loc='left')
    ax = axes[1, 1]
    for size, color, marker in zip((8, 16, 24), COLORS, ('o', 's', '^')):
        selected = [r for r in layouts['cases'] if r['physical_sensors'] == size]
        ax.scatter([r['layout']+(-.12 if r['realization'] == 0 else .12) for r in selected],
                   [r['upper_bound'] for r in selected], color=color, s=17, marker=marker, label=str(size))
    ax.set_xticks([0, 3, 6, 9, 11]); ax.set_yticks([0, .5, 1]); ax.set_ylim(-.05, 1.3)
    ax.set_xlabel('Prescribed layout ID'); ax.set_ylabel('Optimistic bound U')
    ax.legend(loc='upper center', ncol=3, frameon=False, columnspacing=.35, handletextpad=.15, borderaxespad=0)
    ax.set_title('D  Larger fixed traces', loc='left')
    caption = ('Bounded development verification, not a performance comparison. A: complete finite centralized credit-model state counts for B=1–4, with zero invariant violations. B: retained counterexample for the deliberately faulty timeout-refund variant. C: distinct-source reachability and task requirements for the twelve named tiny fixtures; the chronological solver matches the exhaustive-path oracle in all twelve. D: actual optimistic evidence bounds for twelve prescribed layouts and two delay realizations each, with 8/16/24 sensors indicated by markers; all 96 task-level checks match an independent time-expanded graph oracle. Layouts have different prescribed geometry and are not paired causal cut interventions. No controller completion C, distributed-system proof, or field-validation claim is represented.')
    panel_data = {'credit_states': explorer, 'counterexample': counterexample,
                  'tiny_cases': [{'index': i+1, **row} for i, row in enumerate(cases)],
                  'larger_bounds': [{k: r[k] for k in ('layout', 'realization', 'physical_sensors', 'regime', 'contact_count', 'upper_bound', 'input_sha256')} for r in layouts['cases']]}
    panel_path = PROJECT/'data/manifests/fig_dev_theory_panels.json'
    panel_path.write_text(json.dumps(panel_data, indent=2, sort_keys=True)+'\n')
    finish(fig, args.prefix, {'status': 'actual_development_figure', 'confirmatory': False,
           'matplotlib_version': matplotlib.__version__,
           'input_sha256': {str(p.resolve()): digest(p) for p in (args.theory, args.layouts)},
           'panel_data': {'path': str(panel_path.resolve()), 'sha256': digest(panel_path)}}, caption)
    plt.close(fig)
    print(json.dumps({'figure': str(args.prefix), 'oracle_checks': len(cases)+layouts['task_checks']}))


if __name__ == '__main__': main()

#!/usr/bin/env python3
"""Plot only audited, actual local development pilot data; no placeholders."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import statistics

PROJECT = Path(__file__).resolve().parents[1]
KINDS = ('runtime', 'reflection', 'mutation')
COLORS = ('#0072B2', '#E69F00', '#009E73')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_panel(analysis, name):
    item = analysis['panel_data'][name]
    if sha256(item['path']) != item['sha256']:
        raise ValueError('panel checksum mismatch: '+name)
    with Path(item['path']).open() as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', type=Path, default=PROJECT/'work/local_pilot/final_analysis.json')
    parser.add_argument('--prefix', type=Path, default=PROJECT/'figures/fig_dev_local_pilot')
    args = parser.parse_args()
    analysis = json.loads(args.analysis.read_text())
    if analysis.get('status') != 'audited_actual_local_development_evidence' or analysis.get('confirmatory') is not False:
        raise ValueError('audited actual development evidence required')
    requests, telemetry, episodes = (read_panel(analysis, key) for key in ('requests', 'telemetry', 'episodes'))
    requests = [r for r in requests if r['scope'] == 'mixed' and r['status'] == 'completed']
    grouped = [[r for r in requests if r['kind'] == kind] for kind in KINDS]
    if any(not values for values in grouped) or not telemetry or not episodes:
        raise ValueError('actual three-kind mixed workload, telemetry and episode evidence required; no placeholders')
    os.environ['MPLCONFIGDIR'] = str(PROJECT/'cache/matplotlib')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'pdf.fonttype': 42, 'ps.fonttype': 42, 'svg.fonttype': 'none',
                         'svg.hashsalt': 'gprme-local-development-pilot',
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.titleweight': 'bold', 'axes.grid': True,
                         'grid.alpha': .16, 'axes.axisbelow': True})
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.3))
    fig.subplots_adjust(left=.075, right=.92, bottom=.20, top=.88, hspace=.42, wspace=.28)
    fig.suptitle('Local Qwen3-8B pilot', fontsize=21, fontweight='bold', x=.075, ha='left', y=.975)
    settings = analysis['mixed_runs'][0]['serving_configuration']
    for run in analysis['mixed_runs'][1:]:
        if any(run['serving_configuration'].get(key) != settings.get(key) for key in ('dtype', 'concurrent_http_requests', 'context_tokens', 'model_revision')):
            raise ValueError('mixed serving configurations must be shown separately')
    subtitle = f"DEVELOPMENT ONLY  •  {settings['dtype']}, {settings['concurrent_http_requests']} concurrent requests, {settings['context_tokens']:,}-token context"
    fig.text(.075, .934, subtitle, fontsize=11, color='#555555')
    ax = axes[0, 0]
    latencies = [[float(r['end_to_end_seconds']) for r in group] for group in grouped]
    boxes = ax.boxplot(latencies, tick_labels=[f'{kind.title()}\nn={len(group)}' for kind, group in zip(KINDS, grouped)],
                       patch_artist=True, widths=.55, whis=(5, 95),
                       medianprops={'color': '#222222', 'linewidth': 1.6},
                       flierprops={'marker': '.', 'markersize': 2.5, 'alpha': .45})
    for patch, color in zip(boxes['boxes'], COLORS):
        patch.set_facecolor(color); patch.set_alpha(.65)
    ax.set_title('A   Request latency', loc='left', pad=12)
    ax.set_ylabel('End-to-end seconds (log scale)')
    ax.set_yscale('log')
    ax.text(.02, .98, 'Boxes: median and IQR; whiskers: 5–95%; all outliers shown',
            transform=ax.transAxes, va='top', fontsize=8, color='#555555')
    ax = axes[0, 1]
    prompt = [[float(r['prompt_tokens']) for r in group] for group in grouped]
    output = [[float(r['completion_tokens']) for r in group] for group in grouped]
    for position, kind, color, inputs, outputs in zip(range(3), KINDS, COLORS, prompt, output):
        ax.bar(position-.18, statistics.fmean(inputs), .32, color=color, alpha=.85)
        ax.bar(position+.18, statistics.fmean(outputs), .32, color=color, alpha=.35, hatch='///', edgecolor=color)
        ax.text(position-.18, statistics.fmean(inputs)*1.04, f'{statistics.fmean(inputs):.0f}', ha='center', fontsize=9)
        ax.text(position+.18, statistics.fmean(outputs)*1.04, f'{statistics.fmean(outputs):.0f}', ha='center', fontsize=9)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor='#777777', label='Prompt'), Patch(facecolor='#bbbbbb', hatch='///', label='Output')],
              frameon=False, loc='upper right')
    ax.set_xticks(range(3), [k.title() for k in KINDS])
    ax.set_title('B   Actual server token usage', loc='left', pad=12)
    ax.set_ylabel('Mean tokens per completed request')
    ax.set_ylim(0, max(statistics.fmean(v) for v in prompt+output)*1.24)
    ax = axes[1, 0]
    power_ax = ax.twinx()
    runs = sorted({r['run_id'] for r in telemetry})
    lines = []
    for index, run in enumerate(runs):
        data = [r for r in telemetry if r['run_id'] == run]
        elapsed = [float(r['elapsed_seconds'])/60 for r in data]
        memory = [float(r['memory_mean_gib']) if r['memory_mean_gib'] else float('nan') for r in data]
        power = [float(r['power_mean_w']) if r['power_mean_w'] else float('nan') for r in data]
        style = ('-', '--', ':', '-.')[index % 4]
        label_suffix = f' ({index+1})' if len(runs) > 1 else ''
        lines += ax.plot(elapsed, memory, color=COLORS[0], linestyle=style, label='Memory'+label_suffix, linewidth=1.6)
        lines += power_ax.plot(elapsed, power, color='#CC6677', linestyle=style, label='Power'+label_suffix, linewidth=1.1, alpha=.85)
    ax.set_title('C   Selected GPU during mixed workload', loc='left', pad=12)
    ax.set_xlabel('Minutes since first telemetry sample')
    ax.set_ylabel('Device-wide used memory (GiB)', color=COLORS[0])
    power_ax.set_ylabel('Device-wide power (W)', color='#AA4466')
    capacities = [r['telemetry']['memory_total_bytes']/2**30 for r in analysis['mixed_runs'] if r['telemetry'].get('memory_total_bytes')]
    if capacities: ax.set_ylim(0, max(capacities)*1.02)
    power_ax.set_ylim(bottom=0)
    power_ax.grid(False)
    ax.legend(lines, [line.get_label() for line in lines], loc='lower right', frameon=False, fontsize=8)
    ax.text(.02, .98, 'Time-bin means; raw samples and peak retained in audit', transform=ax.transAxes, va='top', fontsize=8, color='#555555')
    ax = axes[1, 1]
    episodes = sorted(episodes, key=lambda r: (int(r['body_count']), r['run_id']))
    for offset, field, color, label in [(-.25, 'issued_requests', COLORS[0], 'Issued requests'),
                                       (0, 'admitted_plans', COLORS[1], 'Admitted plans'),
                                       (.25, 'plans_with_completed_primitive', COLORS[2], 'Plans with completed primitive')]:
        values = [int(r[field]) for r in episodes]
        bars = ax.bar([i+offset for i in range(len(episodes))], values, .23, color=color, label=label)
        ax.bar_label(bars, padding=2, fontsize=8)
    ax.set_xticks(range(len(episodes)), [f"N={r['body_count']} · {r['regime']}\nsource {r['source_version'][:6]}\nvalid tasks {r['valid_tasks']}/{r['issued_tasks']}" for r in episodes])
    ax.set_title('D   Admissions by revision and fleet size', loc='left', pad=12)
    ax.set_ylabel('Requests / admitted plans (counts)')
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylim(0, max(int(r['issued_requests']) for r in episodes)*1.3+1)
    ax.legend(frameon=False, fontsize=8, loc='upper left')
    failed = [f"N={r['body_count']}: {r['status']} ({r['physics_steps']} ticks)" for r in episodes if r['status'] != 'completed' or r['complete_180s_physics'] != 'True']
    statuses = '; '.join(failed) if failed else 'All shown episodes completed their development execution.'
    costs = analysis['observed_cost_all_included_attempts']
    energy = costs['device_energy_joules']
    energy_label = f'{energy/1000:.2f} kJ' if energy is not None else 'unavailable'
    travel = sum(sum(e['sampled_travel_distance_m'].values()) for e in analysis['episodes'])
    fig.text(.075, .11, f"All included attempts: {costs['allocated_gpu_seconds']/3600:.3f} observed allocation GPU h; device energy {energy_label}; sampled body travel {travel:.2f} m.", fontsize=8.8, color='#444444')
    fig.text(.075, .075, 'Mixed requests receive grammar/reference checks; only episode plans are admitted and executed. '+statuses,
             fontsize=8.8, color='#444444')
    fig.text(.075, .047, 'No confirmatory comparisons or performance margins. Episode source hashes separate prospective development revisions.\n'
             'GPU traces include any other work on the selected board; server-internal queue time is unmeasured.',
             fontsize=8.8, color='#444444', linespacing=1.5)
    args.prefix.parent.mkdir(parents=True, exist_ok=True)
    outputs = []
    for suffix in ('pdf', 'svg', 'png'):
        path = args.prefix.with_suffix('.'+suffix)
        metadata = {'CreationDate': None, 'ModDate': None} if suffix == 'pdf' else ({'Date': None} if suffix == 'svg' else {'Software': 'GPR-ME local development pilot'})
        fig.savefig(path, dpi=300, facecolor='white', metadata=metadata)
        outputs.append(path)
    plt.close(fig)
    provenance = {'status': 'actual_development_figure', 'confirmatory': False,
                  'analysis_path': str(args.analysis.resolve()), 'analysis_sha256': sha256(args.analysis),
                  'plot_source_sha256': sha256(__file__), 'matplotlib_version': matplotlib.__version__,
                  'panel_data': analysis['panel_data'],
                  'outputs': {str(p.resolve()): sha256(p) for p in outputs},
                  'caption': 'Local development measurements for one pinned Qwen3-8B BF16 service. A: completed mixed-request end-to-end latency by workload, including client and server waiting. B: actual server-reported mean prompt/output tokens. C: selected-device memory and power over the mixed workload; plotted time-bin means preserve raw traces in the evidence archive. D: separately executed live-model episodes; requests, admissions, and admitted plans with at least one completed primitive share the request/plan unit. Valid-task counts are descriptive single-episode observations. Mixed grammar validation is not engine admission, and this figure establishes no GPR-ME or scaling advantage.'}
    args.prefix.with_name(args.prefix.name+'_provenance.json').write_text(json.dumps(provenance, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'figure_files': [str(p) for p in outputs]}))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Native LNCS-width serving and execution figures from audited actual data."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import statistics

from plot_development_theory import finish

PROJECT = Path(__file__).resolve().parents[1]
COLORS = ('#0072B2', '#D55E00', '#009E73', '#CC79A7', '#666666')
KINDS = ('runtime', 'reflection', 'mutation')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def panel(analysis, key):
    info = analysis['panel_data'][key]
    if digest(info['path']) != info['sha256']:
        raise ValueError('panel checksum mismatch: '+key)
    with Path(info['path']).open() as stream:
        return list(csv.DictReader(stream))


def common_metadata(args, analysis, version):
    return {'status': 'actual_development_figure', 'confirmatory': False,
            'analysis_path': str(args.analysis.resolve()), 'analysis_sha256': digest(args.analysis),
            'panel_data': analysis['panel_data'], 'matplotlib_version': version,
            'source_mapping': [{key: e[key] for key in ('display_id', 'run_id', 'source_version')}
                               for e in analysis['episodes']+analysis['mixed_runs']]}


def plot_serving(plt, args, analysis, version):
    primary = analysis['primary_mixed_run_id']
    requests = [r for r in panel(analysis, 'requests') if r['scope'] == 'mixed' and r['run_id'] == primary and r['status'] == 'completed']
    trace = [r for r in panel(analysis, 'telemetry') if r['run_id'] == primary]
    run = next(r for r in analysis['mixed_runs'] if r['run_id'] == primary)
    groups = [[r for r in requests if r['kind'] == kind] for kind in KINDS]
    if any(not g for g in groups) or not trace:
        raise ValueError('three measured request kinds and actual telemetry required')
    fig, axes = plt.subplots(2, 2, figsize=(4.8, 4.4), layout='constrained')
    rejected = sum(value['validator_rejected'] for value in run['requests'].values())
    truncated = sum(value['truncated'] for value in run['requests'].values())
    fig.suptitle('Development: local serving workload\n'+
                 f"{len(requests):,} completions; {rejected} validator rejections; {truncated} truncation",
                 fontsize=9, fontweight='bold')
    ax = axes[0, 0]
    boxes = ax.boxplot([[float(r['end_to_end_seconds']) for r in g] for g in groups],
        tick_labels=['Run', 'Refl', 'Mut'], patch_artist=True, widths=.5, whis=(5, 95),
        medianprops={'color': 'black', 'linewidth': 1},
        flierprops={'marker': '.', 'markersize': 2, 'alpha': .45})
    for box, color in zip(boxes['boxes'], COLORS): box.set_facecolor(color); box.set_alpha(.6)
    ax.set_ylim(0, max(float(r['end_to_end_seconds']) for r in requests)*1.08)
    ax.set_ylabel('End-to-end seconds')
    ax.set_title('A  Request latency', loc='left')
    ax.set_xlabel('Request type')
    ax = axes[0, 1]
    inputs = [statistics.fmean(float(r['prompt_tokens']) for r in g) for g in groups]
    outputs = [statistics.fmean(float(r['completion_tokens']) for r in g) for g in groups]
    ax.bar([i-.17 for i in range(3)], inputs, .3, color=COLORS[0], label='Prompt')
    ax.bar([i+.17 for i in range(3)], outputs, .3, color=COLORS[1], hatch='///', label='Output')
    ax.set_xticks(range(3), ['Run', 'Refl', 'Mut']); ax.set_ylabel('Mean server tokens')
    ax.set_title('B  Token usage', loc='left'); ax.legend(frameon=False, handlelength=1, loc='upper right')
    ax.set_ylim(0, max(inputs+outputs)*1.35)
    elapsed = [float(r['elapsed_seconds'])/60 for r in trace]
    ax = axes[1, 0]
    memory = [float(r['memory_mean_gib']) if r['memory_mean_gib'] else float('nan') for r in trace]
    ax.plot(elapsed, memory, color=COLORS[0], linewidth=1)
    if run['telemetry'].get('memory_total_bytes'):
        ax.set_ylim(0, run['telemetry']['memory_total_bytes']/2**30*1.02)
    ax.set_xlabel('Elapsed minutes'); ax.set_ylabel('Device memory (GiB)')
    ax.set_title('C  Sampled memory', loc='left')
    ax = axes[1, 1]
    power = [float(r['power_mean_w']) if r['power_mean_w'] else float('nan') for r in trace]
    if any(r['power_mean_w'] for r in trace):
        ax.plot(elapsed, power, color=COLORS[1], linewidth=1); ax.set_ylim(bottom=0)
    else:
        ax.text(.5, .5, 'Power unavailable', ha='center', va='center', transform=ax.transAxes)
    ax.set_xlabel('Elapsed minutes'); ax.set_ylabel('Device power (W)')
    ax.set_title('D  Sampled power', loc='left')
    metadata = common_metadata(args, analysis, version)
    metadata.update(primary_mixed_run_id=primary, serving_configuration=run['serving_configuration'],
                    request_counts={k: len(g) for k, g in zip(KINDS, groups)},
                    context_pool_size=run['context_pool_size'])
    caption = (f"Development serving measurements for {primary}. A: completed runtime (Run), reflection (Refl), and mutation (Mut) request latencies; boxes show median/IQR, whiskers the 5th/95th percentiles, and all outliers. Request distributions describe one workload, not independent episode replicates. B: mean server-reported tokens. C–D: time-bin means of selected-device memory and power; raw sampling and peak/counter summaries are retained. The {run['context_pool_size']}-context pool is cycled from a preceding episode, allowing possible prefix-cache optimism for novel prompts. Reflection validator failures can be length or reference failures, not merely JSON syntax. No engine admission, GPR-ME comparison, or workload-wide forecast follows from the mixed requests. Device measurements include any unrelated work on that GPU.")
    finish(fig, args.figure_dir/'fig_dev_serving', metadata, caption, source=__file__)
    plt.close(fig)


def rejection_groups(episode):
    result = {'Expiry': 0, 'Trunc.': 0, 'Grammar': 0, 'Refs': 0, 'Other': 0}
    for reason, count in episode['rejection_reasons'].items():
        if 'late plan' in reason or 'expired' in reason: category = 'Expiry'
        elif 'truncated' in reason: category = 'Trunc.'
        elif any(text in reason for text in ('argument', 'float', 'allowlisted', 'plan fields')): category = 'Grammar'
        elif any(text in reason for text in ('unknown', 'unavailable', 'precondition')): category = 'Refs'
        else: category = 'Other'
        result[category] += count
    return result


def plot_execution(plt, args, analysis, version):
    episodes = analysis['episodes']
    if not episodes:
        raise ValueError('actual generative episode evidence required')
    labels = [e['display_id'] for e in episodes]; x = list(range(len(episodes)))
    fig, axes = plt.subplots(2, 2, figsize=(4.8, 4.4), layout='constrained')
    fig.suptitle('Development: generated-policy execution', fontsize=9, fontweight='bold')
    ax = axes[0, 0]
    issued = [e['issued_requests'] for e in episodes]
    admitted = [e['admitted_plans'] for e in episodes]
    executed = [e['plans_with_completed_primitive'] for e in episodes]
    ax.bar(x, issued, .7, color='#bbbbbb', label='Issued')
    ax.bar(x, admitted, .45, color=COLORS[2], label='Admitted')
    ax.scatter(x, executed, s=17, marker='D', color='black', label='≥1 primitive', zorder=4)
    ax.set_ylim(0, max(issued)*1.4+1); ax.set_ylabel('Decisions / plans')
    ax.legend(frameon=False, loc='upper left', handlelength=1, borderaxespad=0)
    ax.set_title('A  Decision execution', loc='left')
    ax = axes[0, 1]
    operations = ['move', 'sample', 'inspect', 'request', 'transmit', 'role', 'spawn', 'retire', 'wait']
    values = [[e['completed_primitive_counts'].get(op, 0) for e in episodes] for op in operations]
    vmax = max(max(row) for row in values)
    ax.imshow(values, aspect='auto', cmap='Blues', vmin=0, vmax=max(1, vmax))
    for row, counts in enumerate(values):
        for column, value in enumerate(counts):
            ax.text(column, row, str(value), fontsize=8, ha='center', va='center',
                    color='white' if value > vmax*.55 else 'black')
    ax.set_yticks(range(len(operations)), operations); ax.grid(False)
    ax.set_title('B  Completed primitives', loc='left')
    ax = axes[1, 0]
    grouped = [rejection_groups(e) for e in episodes]
    bottom = [0]*len(episodes)
    for category, color in zip(('Expiry', 'Trunc.', 'Grammar', 'Refs', 'Other'), COLORS):
        values = [g[category] for g in grouped]
        if not any(values): continue
        ax.bar(x, values, .65, bottom=bottom, color=color, label=category)
        bottom = [a+b for a, b in zip(bottom, values)]
    ax.set_ylim(0, max(bottom)*1.4+1); ax.set_ylabel('In-simulation rejections')
    ax.legend(frameon=False, loc='upper left', ncol=2, handlelength=.8,
              columnspacing=.4, handletextpad=.3, borderaxespad=0)
    ax.set_title('C  Rejection events', loc='left')
    ax = axes[1, 1]
    fractions = [e['valid_tasks']/e['issued_tasks'] for e in episodes]
    travel = [sum(e['sampled_travel_distance_m'].values()) for e in episodes]
    ax.scatter([i-.07 for i in x], fractions, marker='o', color=COLORS[1], s=20, label='Valid tasks')
    ax.set_ylim(-.04, 1.1); ax.set_yticks([0, .5, 1]); ax.set_ylabel('Valid / issued tasks')
    second = ax.twinx()
    second.scatter([i+.07 for i in x], travel, marker='x', color=COLORS[0], s=20, label='Travel')
    second.set_ylim(-.04*max(1, max(travel)), max(1, max(travel))*1.1)
    second.set_ylabel('Sampled travel (m)', color=COLORS[0]); second.grid(False)
    second.tick_params(axis='y', colors=COLORS[0])
    ax.yaxis.label.set_color(COLORS[1]); ax.tick_params(axis='y', colors=COLORS[1])
    for i, episode in enumerate(episodes):
        ax.text(i, .05, f"{episode['valid_tasks']}/{episode['issued_tasks']}", rotation=90,
                ha='center', va='bottom', fontsize=8)
    handles, names = ax.get_legend_handles_labels(); more, titles = second.get_legend_handles_labels()
    ax.legend(handles+more, names+titles, loc='upper left', frameon=False, handlelength=.8, borderaxespad=0)
    ax.set_title('D  Service and displacement', loc='left')
    for ax in axes.flat:
        ax.set_xticks(x, labels, rotation=60, ha='right')
        ax.tick_params(axis='x', pad=1)
    metadata = common_metadata(args, analysis, version)
    metadata.update(primitive_counts={e['display_id']: e['completed_primitive_counts'] for e in episodes},
                    rejection_classification={e['display_id']: rejection_groups(e) for e in episodes},
                    total_request_truncations={e['display_id']: e['request_level_truncated_outputs'] for e in episodes},
                    terminal_drain_truncations={e['display_id']: e['terminal_collection_truncated_outputs'] for e in episodes})
    caption = ('Actual development execution, with source revisions and episode IDs mapped in the practical table. A: issued decisions, admitted plans, and admitted plans completing at least one primitive; these are nested counts, not independent replicates. B: completed primitive counts; a move command to the current position can complete without travel. C: rejection events during simulation; total request-level truncations additionally include outputs collected during terminal drain, retained separately in the audit. D: raw valid-task fractions and aggregate polyline travel from recorded trajectory samples. All zero outcomes are retained. Fleet sizes use different development scenarios and do not establish a scaling effect. These episodes do not evaluate searched GPR-ME or registered margins.')
    finish(fig, args.figure_dir/'fig_dev_execution', metadata, caption, source=__file__)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', type=Path, default=PROJECT/'work/local_pilot/final_analysis.json')
    parser.add_argument('--figure-dir', type=Path, default=PROJECT/'figures')
    parser.add_argument('--only', choices=('serving', 'execution', 'both'), default='both')
    args = parser.parse_args()
    analysis = json.loads(args.analysis.read_text())
    if analysis.get('status') != 'audited_actual_local_development_evidence' or analysis.get('confirmatory') is not False:
        raise ValueError('audited actual development data required')
    os.environ['MPLCONFIGDIR'] = str(PROJECT/'cache/matplotlib')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.titlesize': 8.5,
                         'axes.labelsize': 8, 'legend.fontsize': 8, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
                         'pdf.fonttype': 42, 'ps.fonttype': 42, 'svg.fonttype': 'none', 'svg.hashsalt': 'gprme-dev-results',
                         'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
                         'grid.alpha': .15, 'axes.axisbelow': True})
    if args.only in ('serving', 'both'): plot_serving(plt, args, analysis, matplotlib.__version__)
    if args.only in ('execution', 'both'): plot_execution(plt, args, analysis, matplotlib.__version__)
    print(json.dumps({'figure_directory': str(args.figure_dir.resolve()), 'scope': args.only}))


if __name__ == '__main__': main()

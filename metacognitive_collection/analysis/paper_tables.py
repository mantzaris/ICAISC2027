"""Format historical first-study tables for local audit, outside the submission."""
from pathlib import Path
import pandas as pd
from .plot_figures import LABELS

def main():
    root=Path(__file__).resolve().parents[1];data=root/'figures/data'
    tables=root/'.runtime/first_study_tables';tables.mkdir(parents=True,exist_ok=True)
    summary=pd.read_csv(data/'primary_summary.csv')
    methods=['raw','aggregate','attributed','prose','shuffled','fixed','bed','bed_cost','bed_soft','bed_recent','gate_only','proposed','feedback']
    lines=[r'\begin{tabular}{lrrrr}',r'\toprule',r'Method & Stable & Change & Drift & False reports \\',r'\midrule']
    for method in methods:
        values=[]
        for regime in ['stable','world_change','drift','false_reports']:
            row=summary[(summary.method==method)&(summary.regime==regime)&(summary.metric=='post_brier')].iloc[0]
            values.append(f'{row["mean"]:.3f}')
        lines.append(LABELS[method]+' & '+' & '.join(values)+r' \\')
    lines += [r'\bottomrule',r'\end{tabular}']
    (tables/'table_primary.tex').write_text('\n'.join(lines)+'\n')
    effects=pd.read_csv(data/'confirmatory_effects.csv')
    effect_labels={'attributed':'Attributed','aggregate':'Aggregate','proposed':'Reserve','feedback':'Feedback BED','bed_cost':'BED cost','bed_recent':'BED recent'}
    lines=[r'\begin{tabular}{@{}lrrr@{}}',r'\toprule',r'Contrast & Difference & 99\% CI & Holm $p$ \\',r'\midrule']
    for _,row in effects.iterrows():
        label=effect_labels[row.method_a]+' -- '+effect_labels[row.method_b]
        p='<0.001' if row.holm_p<.001 else f'{row.holm_p:.3f}'
        lines.append(f'{label} & ${row.difference:+.4f}$ & $[{row.low:+.4f}, {row.high:+.4f}]$ & ${p}$'+r' \\')
    lines += [r'\bottomrule',r'\end{tabular}']
    (tables/'table_effects.tex').write_text('\n'.join(lines)+'\n')
    guards=pd.read_csv(data/'specificity_guards.csv')
    lines=[r'\begin{tabular}{llrrl}',r'\toprule',r'Contrast & Regime & Mean & Upper bound & Pass \\',r'\midrule']
    short={'feedback':'FB','proposed':'Reserve','attributed':'Attrib.','aggregate':'Agg.','bed_cost':'BED cost','bed_recent':'BED recent'}
    for _,row in guards.iterrows():
        label=short[row.method_a]+' -- '+short[row.method_b]
        passed='yes' if str(row.guard_passes).lower()=='true' else 'no'
        regime='stable' if row.regimes=='stable' else 'change'
        lines.append(f'{label} & {regime} & {row.difference:+.3f} & {row.high:+.3f} & {passed}'+r' \\')
    lines += [r'\bottomrule',r'\end{tabular}']
    (tables/'table_guards.tex').write_text('\n'.join(lines)+'\n')
    effects=pd.read_csv(data/'ablation_effects.csv')
    lines=[r'\begin{tabular}{lrrr}',r'\toprule',r'Contrast & Worlds & Difference & 95\% CI \\',r'\midrule']
    for _,row in effects.iterrows():
        label=LABELS[row.method_a]+' -- '+LABELS[row.method_b]
        lines.append(f'{label} & {int(row.n)} & {row.difference:+.3f} & [{row.low:+.3f}, {row.high:+.3f}]'+r' \\')
    lines += [r'\bottomrule',r'\end{tabular}']
    (tables/'table_ablations.tex').write_text('\n'.join(lines)+'\n')
    print('Formatted four historical audit tables under .runtime/first_study_tables; submission unchanged.')

if __name__=='__main__': main()

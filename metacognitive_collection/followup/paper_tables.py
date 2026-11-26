"""Format frozen CUDA analysis outputs as TeX tables; no new statistics."""
import csv
from pathlib import Path
from runtime.manuscript_blocks import update_generated_block

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'followup/results/evaluation'
PAPER=ROOT/'paper'
LABEL={'bed_recent':'Temporal BED','feedback':'Feedback BED','paced':'Paced + hold',
       'segmented':'Temporal explanations','bed_soft':'BED without age decay','fixed':'Fixed probing'}
SHORT={'bed_recent':'Temporal','feedback':'Feedback','paced':'Paced','segmented':'Segmented'}
CORE=('bed_recent','feedback','paced','segmented')
PAIRS=[(a,b) for a in ('paced','segmented') for b in ('bed_recent','feedback')]


def rows(name):
    with (RESULTS/(name+'.csv')).open() as stream: return list(csv.DictReader(stream))


def match(records,**criteria):
    found=[r for r in records if all(r[k]==v for k,v in criteria.items())]
    assert len(found)==1,(criteria,len(found))
    return found[0]


def f(value):
    value=float(value)
    # Preserve the sign of a small interval endpoint when three decimals
    # would misleadingly display zero. This changes presentation only.
    return f'{value:.4f}' if 0 < abs(value) < .0005 else f'{value:.3f}'
def interval(row): return f"{f(row['difference'])} [{f(row['low'])}, {f(row['high'])}]"
def pair_label(a,b): return SHORT[a]+'--'+SHORT[b]


def table(name,columns,header,body):
    lines=[r'\begin{tabular}{'+columns+'}',r'\toprule',' & '.join(header)+r' \\',r'\midrule']
    lines+=[' & '.join(row)+r' \\' for row in body]
    lines += [r'\bottomrule',r'\end{tabular}']
    update_generated_block(PAPER/'supplement.tex',name,'\n'.join(lines)+'\n')


def main():
    summary=rows('summary');effects=rows('synthetic_effects');guards=rows('specificity_guards')
    native=rows('native_real_effects');components=rows('component_effects');stress=rows('stress_effects')
    native_means={}
    for r in native:
        native_means[r['method_a']]=r['mean_a'];native_means[r['method_b']]=r['mean_b']
    body=[]
    for method in CORE+('bed_soft','fixed'):
        values=[f(match(summary,condition='synthetic_primary',method=method,regime=regime,metric='post_brier')['mean'])
                for regime in ('stable','world_change','drift','false_reports')]
        body.append([LABEL[method],*values,f(native_means[method]) if method in native_means else '--'])
    table('followup_table_primary','lrrrrr',['Method','Stable','Change','Drift','Reversal','Native'],body)
    body=[]
    for a,b in PAIRS:
        body.append([pair_label(a,b),*[interval(match(effects,method_a=a,method_b=b,metric=metric))
                                      for metric in ('post_brier','late_brier')]])
    table('followup_table_effects','lll',['First--second','Early difference [CI]','Late difference [CI]'],body)
    body=[]
    for a,b in PAIRS:
        stable=match(guards,method_a=a,method_b=b,regimes='stable')
        change=match(guards,method_a=a,method_b=b,regimes='world_change')
        body.append([pair_label(a,b),f"{float(stable['difference']):.4f}",f"{float(stable['high']):.4f}",
                     f"{float(change['difference']):.4f}",f"{float(change['high']):.4f}",
                     'Yes' if stable['passes']=='True' and change['passes']=='True' else 'No'])
    table('followup_table_guards','lrrrrc',['Pair',r'$\Delta_{\rm stable}$','Upper',r'$\Delta_{\rm change}$','Upper','Both pass'],body)
    table('followup_table_native','llr',['First--second','Date-level difference [CI]','Holm $p$'],
          [[pair_label(a,b),interval(match(native,method_a=a,method_b=b)),f(match(native,method_a=a,method_b=b)['holm_p'])] for a,b in PAIRS])
    controls=[('paced','paced_no_hold','Paced: remove holding'),('paced','paced_no_pacing','Paced: remove pacing'),
              ('segmented','segmented_uniform','Segmented: uniform proposal'),('segmented','segmented_single','Segmented: single faults'),
              ('segmented','segmented_static','Segmented: no segmentation'),('segmented','segmented_unpaced','Segmented: no pacing')]
    table('followup_table_components','lll',['Full--ablated comparison','Early difference [CI]','Late difference [CI]'],
          [[label,*[interval(match(components,method_a=a,method_b=b,metric=metric)) for metric in ('post_brier','late_brier')]]
           for a,b,label in controls])
    names={'budget_half':'Half budget','missing':'20\% missing','dependence':'Dependent verification',
           'two_faults':'Two faulty sources','repeated':'Repeated exposures: first',
           'real_drift':'Real recordings + drift','real_reversal':'Real recordings + reversal'}
    table('followup_table_stress','lll',['Condition','Paced--temporal [CI]','Segmented--temporal [CI]'],
          [[label,*[interval(match(stress,condition=condition,method_a=a,method_b='bed_recent')) for a in ('paced','segmented')]]
           for condition,label in names.items()])
    print('Updated six inline supplementary tables directly from CUDA result tables.')


if __name__=='__main__': main()

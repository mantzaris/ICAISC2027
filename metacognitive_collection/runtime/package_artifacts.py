"""Validate completed evidence and build review/source archives locally."""
import hashlib
import argparse
import gzip
import json
import os
import re
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path
from runtime.audit_delivery import MAX_MANUSCRIPT_PAGES

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def check_page_count(path):
    info=subprocess.check_output(['pdfinfo',str(path)],text=True)
    pages=int(re.search(r'^Pages:\s+(\d+)',info,re.MULTILINE).group(1))
    assert 1<=pages<=MAX_MANUSCRIPT_PAGES,(str(path),pages,'12-page manuscript ceiling')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--with-records',action='store_true');args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    protocol=json.loads((root/'preregistration.json').read_text())
    claims=json.loads((root/'results/claims.json').read_text())
    replay=json.loads((root/'results/replay_audit.json').read_text())
    completion=json.loads((root/'results/pipeline_completion.json').read_text())
    assert claims['n_episodes']==protocol['expected']['episodes']
    assert claims['n_steps']==protocol['expected']['decision_epochs']
    assert claims['generated_calls']==protocol['expected']['rollout_generations']
    assert replay['episodes']==claims['n_episodes'] and replay['decisions']==claims['n_steps']
    assert replay['status']=='passed' and completion['status']=='complete'
    for name,d in json.loads((root/'results/checksums.json').read_text()).items():
        assert digest(root/'results'/name)==d
    with gzip.open(root/'results/same_history_probes.jsonl.gz','rt') as stream:
        probes=[json.loads(line) for line in stream]
    expected_probes={(seed+100000*regime,offset,method)
                     for seed in range(30000,30012) for regime in range(4)
                     for offset in (4,12,20) for method in ('attributed','aggregate','shuffled')}
    assert len(probes)==protocol['expected']['same_history_probe_generations']
    assert {(p['seed'],p['offset'],p['method']) for p in probes}==expected_probes
    source=hashlib.sha256()
    for path in sorted((root/'src').glob('*.py')): source.update(path.name.encode());source.update(path.read_bytes())
    assert source.hexdigest()==protocol['source_sha256']
    figures=['fig01_method','fig02_performance','fig03_tradeoffs','fig04_mechanism','fig05_robustness']
    for name in figures:
        manifest=json.loads((root/'figures'/f'{name}.manifest.json').read_text())
        assert manifest['plot_code_sha256']==digest(root/'analysis/plot_figures.py')
        assert manifest['implementation_commit']==protocol['implementation_commit']
        for extension in ('pdf','svg','png'): assert (root/'figures'/f'{name}.{extension}').stat().st_size>1000
        for name,d in manifest['inputs'].items(): assert digest(root/'figures/data'/name)==d
    followup=root/'followup'
    if (followup/'protocol.json').exists():
        fp=json.loads((followup/'protocol.json').read_text())
        fc=json.loads((followup/'results/evaluation/claims.json').read_text())
        fr=json.loads((followup/'results/replay.json').read_text())
        done=json.loads((followup/'results/pipeline_completion.json').read_text())
        assert done['status']=='complete' and fr['status']=='passed'
        for key in ('episodes','decisions','generations'): assert fc[key]==fp['expected'][key]
        for key in ('episodes','decisions'): assert fr[key]==fc[key]
        assert fr['prompt_checks']==fc['generations']
        assert fr['invalid_outputs']==fc['invalid_generations']
        for relative,d in {**fp['code_hashes'],**fp['analysis_hashes'],**fp['resource_sha256']}.items():
            assert digest(root/relative)==d,relative
        for name,d in json.loads((followup/'results/evaluation/checksums.json').read_text()).items():
            assert digest(followup/'results/evaluation'/name)==d
        for name in ('followup01_method','followup02_synthetic','followup03_real','followup04_robustness','followup05_traces','followup_supp01_real_worst'):
            manifest=json.loads((followup/'figures'/f'{name}.manifest.json').read_text())
            assert manifest['plot_code_sha256']==digest(followup/'plot_figures.py')
            assert manifest['protocol_sha256']==digest(followup/'protocol.json')
            for extension in ('pdf','svg','png'): assert (followup/'figures'/f'{name}.{extension}').stat().st_size>1000
            for name,d in manifest['inputs'].items(): assert digest(followup/'figures/data'/name)==d
    review=root/'paper/main.pdf'
    check_page_count(review)
    text=subprocess.check_output(['pdftotext',str(review),'-'],text=True)
    authors=json.loads((root/'paper/authors.json').read_text())
    for author in authors['authors']:
        assert author['name'] not in text and author['email'] not in text
    for marker in ('TODO','TBD','INSERT RESULTS'): assert marker not in text
    output=root/'artifacts';output.mkdir(exist_ok=True)
    shutil.copy2(review,output/'ICAISC2027_anonymous_review.pdf')
    obsolete=output/'ICAISC2027_anonymous_supplement.pdf'
    if obsolete.exists(): obsolete.unlink()
    # Flat, publisher-friendly source bundle, with the user-supplied author details.
    stage=root/'.runtime/submission_source'
    # Rebuild this generated staging directory so retired fragments cannot leak
    # into a later submission archive.
    if stage.exists(): shutil.rmtree(stage)
    stage.mkdir(parents=True)
    (stage/'figures').mkdir(exist_ok=True)
    for name in ('main.tex','references.bib'):
        p=root/'paper'/name
        if p.suffix=='.tex':
            source=p.read_text()
            assert not re.search(r'\\(?:input|include)\b',source),name
            assert 'supplement' not in source.lower(),name
            (stage/name).write_text(source.replace('../followup/figures/','figures/').replace('../figures/','figures/').replace('{template/splncs04}','{splncs04}'))
        else: shutil.copy2(p,stage/name)
    main_tex=(stage/'main.tex').read_text().replace('\\anonymoustrue','\\anonymousfalse').replace('{{../figures/}}','{{figures/}}').replace('{template/splncs04}','{splncs04}')
    (stage/'main.tex').write_text(main_tex)
    for name in ('llncs.cls','splncs04.bst'): shutil.copy2(root/'paper/template'/name,stage/name)
    # Include only figures actually used by the main manuscript.
    figure_names=re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}',main_tex)
    for name in sorted(set(figure_names)):
        assert Path(name).name==name and Path(name).suffix=='.pdf',name
        paths=[folder/name for folder in (followup/'figures',root/'figures') if (folder/name).is_file()]
        assert len(paths)==1,(name,paths)
        shutil.copy2(paths[0],stage/'figures'/name)
    (stage/'README.txt').write_text(
        'ICAISC 2027 main-paper submission sources. Compile main.tex with latexmk -pdf.\n'
        'main.tex contains the complete text, equations, comparison tables, captions, and author block, with no external TeX includes.\n'
        'Edit the single references.bib for references. Figure PDFs and the publisher class/style remain separate assets.\n'
        'Only the figures used in main.tex are included. There is no supplementary manuscript or additional review attachment.\n'
        'Both versions fit within the project ceiling of 12 pages including references, following ICAISC\'s preferred length.\n'
        'The source defaults to named mode with the supplied author details. Set anonymoustrue for review or anonymousfalse for named output.\n'
        'The separately supplied review PDF is anonymous.\n')
    subprocess.run(['latexmk','-pdf','-interaction=nonstopmode','-halt-on-error','main.tex'],cwd=stage,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    check_page_count(stage/'main.pdf')
    named_text=subprocess.check_output(['pdftotext',str(stage/'main.pdf'),'-'],text=True)
    for author in authors['authors']: assert author['name'] in named_text
    shutil.copy2(stage/'main.pdf',output/'ICAISC2027_author_version.pdf')
    with zipfile.ZipFile(output/'ICAISC2027_submission_sources.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for p in sorted(stage.rglob('*')):
            if p.is_file() and p.name!='DescriptionTexts.txt' and p.suffix in ('.tex','.bib','.bbl','.cls','.bst','.pdf','.txt'):
                if p.suffix=='.pdf' and p.parent==stage: continue
                archive.write(p,p.relative_to(stage))
    # Full compact reproducibility bundle. Bulk runs and weights stay separate.
    excluded={'.runtime','.cache','.venv','runs','artifacts','__pycache__','.pytest_cache','models','third_party'}
    with zipfile.ZipFile(output/'ICAISC2027_reproducibility.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for directory,subdirs,files in os.walk(root):
            subdirs[:]=sorted(d for d in subdirs if d not in excluded)
            for name in sorted(files):
                p=Path(directory)/name;relative=p.relative_to(root)
                # This report hashes the finished archives and is regenerated
                # after packaging; including it would create a recursive/stale record.
                if relative.as_posix()=='runtime/delivery_validation.json': continue
                if p.name!='DescriptionTexts.txt' and p.suffix not in ('.pyc','.aux','.log','.out','.fls','.fdb_latexmk','.blg'):
                    archive.write(p,Path(root.name)/relative)
    if args.with_records:
        audits=json.loads((root/'results/audit_manifest.json').read_text())
        for run in audits:
            for relative,d in run['file_sha256'].items(): assert digest(root/relative)==d
        with tarfile.open(output/'ICAISC2027_run_records.tar.gz','w:gz',compresslevel=3) as archive:
            archive.add(root/'runs',arcname=Path(root.name)/'runs')
        if (followup/'protocol.json').exists():
            audits=json.loads((followup/'results/evaluation/audit.json').read_text())
            for run in audits:
                for relative,d in run['sha256'].items(): assert digest(root/relative)==d,relative
            with tarfile.open(output/'ICAISC2027_followup_run_records.tar.gz','w:gz',compresslevel=3) as archive:
                archive.add(followup/'runs',arcname=Path(root.name)/'followup/runs')
    checks={p.name:digest(p) for p in output.iterdir() if p.is_file() and p.name!='checksums.json'}
    (output/'checksums.json').write_text(json.dumps(checks,indent=2)+'\n')
    print(json.dumps({'status':'validated and packaged','artifacts':checks},indent=2))

if __name__=='__main__': main()

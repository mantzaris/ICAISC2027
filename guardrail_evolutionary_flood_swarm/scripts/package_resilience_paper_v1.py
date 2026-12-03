#!/usr/bin/env python3
"""Package and independently rebuild the reviewed self-contained resilience paper."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / 'manuscript/evidence_resilience_v1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--report', required=True)
    parser.add_argument('--review', required=True)
    args = parser.parse_args()
    out = Path(args.out).resolve()
    report_path = Path(args.report).resolve()
    review_path = Path(args.review).resolve()
    if ROOT / 'work' not in out.parents or out.exists():
        raise ValueError('Fresh project work directory required')
    review = json.loads(review_path.read_text())
    subprocess.run([str(ROOT / '.venv/bin/python'), str(PAPER / 'verify.py'),
                    '--report', str(report_path), '--review', str(review_path), '--local'], check=True)
    out.mkdir(parents=True)
    source = out / 'source'
    source.mkdir()
    (source / 'figures').mkdir()
    shutil.copyfile(PAPER / 'main.tex', source / 'main.tex')
    shutil.copyfile(report_path.parent / 'results.tex', source / 'results.tex')
    shutil.copyfile(ROOT / 'manuscript/template/llncs.cls', source / 'llncs.cls')
    for name in ('figure1_storyboard','figure2_primary','figure3_controls','figure4_mechanism_cost'):
        shutil.copyfile(report_path.parent / 'figures' / (name + '.pdf'), source / 'figures' / (name + '.pdf'))
    (source / 'paper.tex').write_text('\\def\\DataDir{.}\n\\def\\FigureDir{figures}\n\\input{main.tex}\n')
    (source / 'README.txt').write_text(f'''One self-contained paper; no research supplement is required.
Build from this directory with pdflatex paper.tex, repeated three times.
Requires the standard LaTeX packages named in main.tex, including
newtxtext/newtxmath and algorithm/algpseudocode. llncs.cls is included.
All result text and four vector figures are included; typesetting requires no
model, dataset, network access or project-specific absolute path.

This package reproduces the reviewed {review['pages']}-page anonymous paper.
Author identities remain placeholders. Before actual submission, authors must
prepare identities for the non-anonymous sources requested by ICAISC 2027,
while keeping the review PDF anonymous. No submission has been performed.
The official instructions prefer around 12 pages: https://icaisc.eu/#submission

This targeted evidence-selection/resilience study uses a designed simulated
relay-upload task, one frozen model and one common prompt. It includes all
2,328 prospectively declared evaluation episodes and both development pilots.
It does not complete the original evolutionary confirmatory protocol or claim
field deployment, learned failover, or general language-model superiority.
Every primary hypothesis and control, including any failure, is reported.
''')
    manifest = {'schema':'gprme.resilience_portable_sources.v1',
                'reviewed_paper_sha256':review['pdf']['sha256'],
                'files':{str(p.relative_to(source)):sha(p) for p in sorted(source.rglob('*')) if p.is_file()},
                'pages':review['pages'],'supplement_required':False}
    (source / 'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    archive = out / 'ICAISC2027-evidence-resilience-LaTeX.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(source.rglob('*')):
            if p.is_file():
                z.write(p,str(p.relative_to(source)))
    check = out / 'portable_check'
    check.mkdir()
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        z.extractall(check)
    for name,expected in manifest['files'].items():
        assert sha(check / name) == expected
    env = dict(os.environ,TEXINPUTS=':',SOURCE_DATE_EPOCH='1796256000')
    started = time.perf_counter()
    for i in range(1,4):
        with (check / f'build-{i}.log').open('xb') as log:
            subprocess.run(['pdflatex','-halt-on-error','-interaction=nonstopmode','paper.tex'],cwd=check,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    elapsed = time.perf_counter()-started
    old = Path(review['pdf']['path'])
    if not old.is_absolute():
        old = ROOT / old
    def extracted(path):
        return subprocess.run(['pdftotext',str(path),'-'],capture_output=True,check=True).stdout
    assert extracted(old) == extracted(check / 'paper.pdf'), 'Portable text differs'
    render = check / 'render'
    render.mkdir()
    subprocess.run(['pdftoppm','-r','110','-png',str(check / 'paper.pdf'),str(render / 'page')],check=True)
    renders={p.name:sha(p) for p in sorted(render.glob('page-*.png'))}
    assert renders == review['render_sha256'], 'Portable rendered pages differ'
    receipt = {'schema':'gprme.resilience_portable_rebuild.v1',
               'status':'all_rendered_pages_and_extracted_text_identical',
               'source_archive':{'path':str(archive.relative_to(ROOT)),'sha256':sha(archive),'bytes':archive.stat().st_size},
               'reviewed_pdf':review['pdf'],
               'portable_pdf':{'path':str((check/'paper.pdf').relative_to(ROOT)),'sha256':sha(check/'paper.pdf')},
               'review_sha256':sha(review_path),'pages':review['pages'],
               'source_files':len(manifest['files'])+1,'three_pass_build_wall_seconds':elapsed,
               'render_sha256':renders,'actual_model_calls':0,'supplement_required':False}
    (out / 'portable_rebuild.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='render_sha256'},indent=2))


if __name__ == '__main__':
    main()

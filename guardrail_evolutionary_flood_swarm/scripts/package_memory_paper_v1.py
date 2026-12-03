#!/usr/bin/env python3
"""Package and independently rebuild the reviewed self-contained memory paper."""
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
PAPER = ROOT / 'manuscript/memory_selfcontained_v1'

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    out = Path(args.out).resolve()
    if ROOT / 'work' not in out.parents or out.exists():
        raise ValueError('Fresh project work directory required')
    review = json.loads((PAPER / 'visual_review.json').read_text())
    subprocess.run([str(ROOT / '.venv/bin/python'), str(PAPER / 'verify.py'), '--local'], check=True)
    out.mkdir(parents=True)
    source = out / 'source'
    source.mkdir()
    (source / 'figures').mkdir()
    for name in ('main.tex','results.tex'):
        shutil.copyfile(PAPER / name, source / name)
    shutil.copyfile(ROOT / 'manuscript/template/llncs.cls', source / 'llncs.cls')
    oldfigs = ('figure1_episode_storyboard','figure2_design_search','figure3_comparison','figure5_scope_transfer_cost')
    for name in oldfigs:
        shutil.copyfile(ROOT / 'figures/compact_selfcontained_v5' / (name + '.pdf'), source / 'figures' / (name + '.pdf'))
    shutil.copyfile(ROOT / 'figures/memory_study_v1/figure_memory.pdf', source / 'figures/figure_memory.pdf')
    (source / 'paper.tex').write_text('\\def\\CompactDataDir{.}\n\\def\\CompactFigureDir{figures}\n\\def\\MemoryFigureDir{figures}\n\\input{main.tex}\n')
    (source / 'README.txt').write_text('''One self-contained paper; no research supplement is required.
Build from this directory with pdflatex paper.tex, repeated three times.
Requires a LaTeX installation with the standard packages named in main.tex,
including newtxtext/newtxmath and algorithm/algpseudocode. llncs.cls is included.
All numerical macros and five vector figures are included; no model, dataset,
network access or project-specific absolute path is required to typeset it.

This package reproduces the reviewed 15-page anonymous paper. Author identities
remain placeholders. The conference asks for an anonymous PDF and non-anonymous
source files; authors must prepare those identities before actual submission.
The official instructions prefer around 12 pages and did not state a hard maximum
on December 3, 2026: https://icaisc.eu/#submission

The memory extension is exploratory: 72 primary episodes, three superseded
completions and one failed partial attempt, all costs retained. No live joint-set
advantage was exercised; the original confirmatory experiment remains unfulfilled.
The 128 synthetic selector cases are not swarm-performance evidence.
''')
    manifest = {'schema':'gprme.memory_portable_sources.v1','paper_sha256':review['pdf']['sha256'],
                'files':{str(p.relative_to(source)):sha(p) for p in sorted(source.rglob('*')) if p.is_file()},
                'pages':15,'supplement_required':False}
    (source / 'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    archive = out / 'ICAISC2027-memory-study-LaTeX.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(source.rglob('*')):
            if p.is_file(): z.write(p,str(p.relative_to(source)))
    check = out / 'portable_check'
    check.mkdir()
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        z.extractall(check)
    for name,expected in manifest['files'].items():
        assert sha(check / name) == expected
    env = dict(os.environ,TEXINPUTS=':')
    started = time.perf_counter()
    for i in range(1,4):
        with (check / f'build-{i}.log').open('xb') as log:
            subprocess.run(['pdflatex','-halt-on-error','-interaction=nonstopmode','paper.tex'],cwd=check,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    elapsed = time.perf_counter()-started
    old = ROOT / review['pdf']['path']
    def text(p):
        return subprocess.run(['pdftotext',str(p),'-'],capture_output=True,check=True).stdout
    assert text(old) == text(check / 'paper.pdf'), 'Portable text differs'
    render = check / 'render'
    render.mkdir()
    subprocess.run(['pdftoppm','-r','110','-png',str(check / 'paper.pdf'),str(render / 'page')],check=True)
    renders={p.name:sha(p) for p in sorted(render.glob('page-*.png'))}
    assert renders == review['render_sha256'], 'Portable rendered pages differ'
    receipt = {'schema':'gprme.memory_portable_rebuild.v1','status':'all_15_rendered_pages_and_extracted_text_identical',
               'source_archive':{'path':str(archive.relative_to(ROOT)),'sha256':sha(archive),'bytes':archive.stat().st_size},
               'reviewed_pdf':review['pdf'],'portable_pdf':{'path':str((check/'paper.pdf').relative_to(ROOT)),'sha256':sha(check/'paper.pdf')},
               'review_sha256':sha(PAPER/'visual_review.json'),'pages':15,'source_files':len(manifest['files'])+1,
               'three_pass_build_wall_seconds':elapsed,'render_sha256':renders,'actual_model_calls':0,'supplement_required':False}
    (out / 'portable_rebuild.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='render_sha256'},indent=2))

if __name__ == '__main__':
    main()

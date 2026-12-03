#!/usr/bin/env python3
"""Package anonymous paper sources and prove a standalone deterministic rebuild."""
import argparse, hashlib, json, os, re, shutil, subprocess, zipfile
from pathlib import Path

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,cwd,env): return subprocess.check_output(cmd,cwd=cwd,env=env,stderr=subprocess.STDOUT)
def package(build,out):
    assert not out.exists(); out.mkdir(parents=True)
    source=out/'sources';source.mkdir();(source/'figures').mkdir()
    for name in ('main.tex','paper.tex','numbers.tex','diagnostics.tex','llncs.cls'):
        shutil.copyfile(build/name,source/name)
    for p in sorted((build/'figures').glob('*.pdf')):shutil.copyfile(p,source/'figures'/p.name)
    (source/'README.txt').write_text('Anonymous, self-contained paper source. No external data or supplement is needed to read the paper.\nBuild with TeX Live including the LNCS, newtx, algorithm and algpseudocode packages:\nSOURCE_DATE_EPOCH=1796328000 FORCE_SOURCE_DATE=1 pdflatex -interaction=nonstopmode -halt-on-error paper.tex\nRun this command twice. The fixed epoch reproduces the reviewed PDF metadata.\n')
    files={str(p.relative_to(source)):sha(p) for p in sorted(source.rglob('*')) if p.is_file()}
    (source/'source_manifest.json').write_text(json.dumps({'schema':'gprme.execution_portable_sources.v2','files':files,'reviewed_pdf_sha256':sha(build/'paper.pdf')},indent=2)+'\n')
    archive=out/'anonymous-paper-sources.zip'
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted(source.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(source))
    rebuilt=out/'rebuild';rebuilt.mkdir()
    with zipfile.ZipFile(archive) as z:z.extractall(rebuilt)
    for name,digest in files.items():assert sha(rebuilt/name)==digest
    env=dict(os.environ,SOURCE_DATE_EPOCH='1796328000',FORCE_SOURCE_DATE='1')
    for i in range(2):(rebuilt/f'build-{i}.log').write_bytes(run(['pdflatex','-interaction=nonstopmode','-halt-on-error','paper.tex'],rebuilt,env))
    assert sha(rebuilt/'paper.pdf')==sha(build/'paper.pdf'),'PDF differs from reviewed build'
    text=run(['pdftotext','-layout','paper.pdf','-'],rebuilt,env)
    assert text==(build/'paper.txt').read_bytes(),'text differs'
    (rebuilt/'paper.txt').write_bytes(text)
    run(['pdftoppm','-png','-r','110','paper.pdf','page'],rebuilt,env)
    pages=sorted(build.glob('page-*.png'))
    assert len(pages)==len(list(rebuilt.glob('page-*.png')))
    for p in pages:assert sha(rebuilt/p.name)==sha(p),p.name
    issues=[line for line in (rebuilt/'paper.log').read_text().splitlines() if any(x in line for x in ('Overfull','undefined','multiply defined'))]
    assert not issues,issues
    receipt={'schema':'gprme.execution_portable_rebuild.v2','status':'pdf_text_and_all_page_rasters_identical',
        'reviewed_pdf':{'path':str(build/'paper.pdf'),'sha256':sha(build/'paper.pdf')},
        'portable_pdf':{'path':str(rebuilt/'paper.pdf'),'sha256':sha(rebuilt/'paper.pdf')},
        'archive':{'path':str(archive),'sha256':sha(archive),'bytes':archive.stat().st_size},
        'pages':len(pages),'files':files,'latex_issues':issues}
    (out/'verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'pages':len(pages),'archive_bytes':archive.stat().st_size}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();package(a.build.resolve(),a.out.resolve())

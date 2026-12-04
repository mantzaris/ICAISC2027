#!/usr/bin/env python3
"""Build one self-contained anonymous PDF from completed audited results."""
import argparse,hashlib,json,os,re,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def main(report,out):
 r=read(report/'report.json');assert sha(r['results']['path'])==r['results']['sha256']
 results=read(r['results']['path']);assert results['status']=='all_declared_rows_independently_audited' and len(results['records'])==352
 diagnostics=read(report/'diagnostics.json');assert diagnostics['fresh_results_sha256']==r['results']['sha256']
 assert not out.exists();out.mkdir(parents=True)
 for name in ('main.tex','paper.tex'):shutil.copyfile(ROOT/'manuscript/execution_evidence_v3'/name,out/name)
 for name in ('numbers.tex','diagnostics.tex'):shutil.copyfile(report/name,out/name)
 shutil.copyfile(ROOT/'manuscript/template/llncs.cls',out/'llncs.cls');shutil.copytree(report/'figures',out/'figures')
 (out/'paper.tex').write_text('\\def\\DataDir{.}\n\\def\\FigureDir{figures}\n\\input{main.tex}\n')
 env=dict(os.environ,SOURCE_DATE_EPOCH='1796328000',FORCE_SOURCE_DATE='1')
 for i in range(2):
  with (out/f'build-{i}.log').open('wb') as log:subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','paper.tex'],cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 text=subprocess.check_output(['pdftotext','-layout',str(out/'paper.pdf'),'-'],text=True);(out/'paper.txt').write_text(text)
 info=subprocess.check_output(['pdfinfo',str(out/'paper.pdf')],text=True);pages=int(re.search(r'Pages:\s+(\d+)',info).group(1))
 log=(out/'paper.log').read_text();issues=[line for line in log.splitlines() if any(term in line for term in ('Overfull','undefined','multiply defined'))]
 assert not any(x in text for x in ('/home/','meow','TODO','PLACEHOLDER','??')),'unresolved content or identifying path'
 assert len(text.split('\f'))-1==pages and all(len(p.strip())>80 for p in text.split('\f')[:-1]),'blank/incorrect page count'
 source=(out/'main.tex').read_text();assert source.count('\\begin{figure}')==4 and source.count('\\begin{table}')==2 and source.count('\\begin{algorithm}')==1
 subprocess.run(['pdftoppm','-png','-r','110',str(out/'paper.pdf'),str(out/'page')],check=True)
 receipt={'schema':'gprme.execution_pdf_build.v3','report':{'path':str(report/'report.json'),'sha256':sha(report/'report.json')},
  'diagnostics_sha256':sha(report/'diagnostics.json'),'pdf_sha256':sha(out/'paper.pdf'),'pages':pages,'figures':4,'tables':2,'algorithms':1,
  'latex_issues':issues,'anonymity_path_check':True,'visually_reviewed':False,
  'build_environment':{'SOURCE_DATE_EPOCH':env['SOURCE_DATE_EPOCH'],'FORCE_SOURCE_DATE':'1','pdflatex':subprocess.check_output(['pdflatex','--version'],text=True).splitlines()[0]},
  'source_sha256':{p.name:sha(p) for p in out.glob('*.tex')},'page_sha256':{p.name:sha(p) for p in out.glob('page-*.png')}}
 (out/'build_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps({k:receipt[k] for k in ('pages','pdf_sha256','latex_issues','visually_reviewed')},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.report.resolve(),a.out.resolve())

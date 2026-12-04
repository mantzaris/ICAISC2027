#!/usr/bin/env python3
"""Render an audited self-contained paper or explicitly incomplete layout preview."""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[2]))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--report');p.add_argument('--preview',action='store_true');p.add_argument('--source-dir',default=str(Path(__file__).resolve().parent));a=p.parse_args()
 out=Path(a.out).resolve();source=Path(a.source_dir).resolve();assert ROOT/'work' in out.parents and not out.exists();out.mkdir(parents=True)
 if a.preview:
  report=out
  names=['AbstractResults','StoryboardCaption','PilotResults','PrimaryResults','MechanismResults','ControlResults','CostResults','Interpretation','ProvenanceResults','ConclusionResults']
  (out/'results.tex').write_text('\\ResultsReadyfalse\n'+'\n'.join('\\newcommand{\\'+n+'}{Result pending complete-stage audit.}' for n in names)+'\n\\newcommand{\\ResultsTable}{\\begin{tabular}{lr}Arm&Result\\\\\\hline Declared arms&Pending\\end{tabular}}\n')
 else:
  assert a.report;report=Path(a.report).resolve();receipt=json.loads((report/'report.json').read_text());assert receipt['status']=='complete_audited_results_reported'
  for name,expected in receipt['publication_files_sha256'].items():assert sha(report/name)==expected
 figures=report/'figures';wrapper=out/'paper.tex';wrapper.write_text('\\def\\DataDir{'+str(report)+'}\n\\def\\FigureDir{'+str(figures)+'}\n\\input{'+str(source/'main.tex')+'}\n')
 env=dict(os.environ,TEXINPUTS=str(ROOT/'manuscript/template')+':'+os.environ.get('TEXINPUTS',''),SOURCE_DATE_EPOCH='1796256000')
 for i in range(1,4):
  with (out/f'build-pass-{i}.log').open('xb') as log:subprocess.run(['pdflatex','-halt-on-error','-interaction=nonstopmode','-output-directory='+str(out),str(wrapper)],env=env,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
 pdf=out/'paper.pdf';info=subprocess.check_output(['pdfinfo',str(pdf)],text=True);(out/'pdfinfo.txt').write_text(info)
 render=out/'render';render.mkdir();subprocess.run(['pdftoppm','-r','110','-png',str(pdf),str(render/'page')],check=True)
 count=int(re.search(r'^Pages:\s+(\d+)',info,re.M).group(1));pages=sorted(render.glob('page-*.png'));assert len(pages)==count
 log=(out/'paper.log').read_text();warnings=[s for s in log.splitlines() if re.search(r'(Overfull|Underfull|undefined|Warning:)',s)]
 receipt={'schema':'gprme.resilience_paper_build.v1','preview':a.preview,'status':'rendered_pending_visual_review','pages':count,'pdf':{'path':str(pdf),'sha256':sha(pdf)},'source_sha256':{n:sha(source/n) for n in ['main.tex','build.py']},'render_sha256':{p.name:sha(p) for p in pages},'warnings':warnings,'report':None if a.preview else {'path':str(report/'report.json'),'sha256':sha(report/'report.json')}}
 (out/'build.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k!='render_sha256'}))
if __name__=='__main__':main()

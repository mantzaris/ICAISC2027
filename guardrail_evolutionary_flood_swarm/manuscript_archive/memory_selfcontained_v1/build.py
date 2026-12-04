#!/usr/bin/env python3
"""Build and render a separate compact manuscript; never claims visual review."""
import argparse,hashlib,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[2]))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--results');p.add_argument('--resources');p.add_argument('--figures');p.add_argument('--memory-results');p.add_argument('--memory-resources');p.add_argument('--memory-figures');p.add_argument('--preview',action='store_true');p.add_argument('--source-dir',default=str(Path(__file__).resolve().parent));a=p.parse_args()
 out=Path(a.out).resolve();source=Path(a.source_dir).resolve()
 if ROOT/'work' not in out.parents:raise ValueError('Build products must remain in project work/')
 if out.exists():raise FileExistsError('new build directory required; prior attempts retained')
 out.mkdir(parents=True);command=[sys.executable,str(source/'write_results.py'),'--out',str(out)]
 if a.preview:command.append('--preview')
 else:
  if not all([a.results,a.resources,a.figures,a.memory_results,a.memory_resources,a.memory_figures]):raise ValueError('complete audited data required')
  command+=['--results',a.results,'--resources',a.resources,'--figures',a.figures,'--memory-results',a.memory_results,'--memory-resources',a.memory_resources,'--memory-figures',a.memory_figures]
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',GPRME_PROJECT_ROOT=str(ROOT),TEXINPUTS=str(ROOT/'manuscript/template')+':'+os.environ.get('TEXINPUTS',''))
 with (out/'data-generation.log').open('xb') as log:subprocess.run(command,env=env,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
 wrapper=out/'compact_study.tex';memory_figures=Path(a.memory_figures).resolve() if a.memory_figures else out/'no-measured-figures';figures=Path(a.figures).resolve() if a.figures else out/'no-measured-figures'
 wrapper.write_text('\\def\\MemoryFigureDir{'+str(memory_figures)+'}\n'+'\\def\\CompactDataDir{'+str(out)+'}\n\\def\\CompactFigureDir{'+str(figures)+'}\n\\input{'+str(source/'main.tex')+'}\n')
 for i in range(1,4):
  with (out/f'build-pass-{i}.txt').open('xb') as log:subprocess.run(['pdflatex','-halt-on-error','-interaction=nonstopmode','-output-directory='+str(out),str(wrapper)],env=env,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
 pdf=out/'compact_study.pdf';info=subprocess.run(['pdfinfo',str(pdf)],capture_output=True,text=True,check=True).stdout;(out/'pdfinfo.txt').write_text(info)
 fonts=subprocess.run(['pdffonts',str(pdf)],capture_output=True,text=True,check=True).stdout;(out/'pdffonts.txt').write_text(fonts)
 rendered=out/'render';rendered.mkdir();subprocess.run(['pdftoppm','-r','110','-png',str(pdf),str(rendered/'page')],cwd=ROOT,check=True)
 pages=sorted(rendered.glob('page-*.png'));count=int(re.search(r'^Pages:\s+(\d+)',info,re.M).group(1));assert len(pages)==count
 log=(out/'compact_study.log').read_text();warnings=[line for line in log.splitlines() if re.search(r'(Overfull|Underfull|undefined|Warning:)',line)]
 receipt={'schema':'gprme.compact_manuscript_build.v1','status':'layout_preview_rendered_not_study_results' if a.preview else 'audited_results_pdf_rendered_pending_visual_review','preview':a.preview,'visual_review_complete':False,'pages':count,'render_dpi':110,'source_dir':str(source),'source_sha256':{p.name:sha(p) for p in source.iterdir() if p.is_file()},'pdf':{'path':str(pdf),'sha256':sha(pdf)},'result_provenance':{'path':str(out/'provenance.json'),'sha256':sha(out/'provenance.json')},'render_sha256':{p.name:sha(p) for p in pages},'latex_warnings':warnings,'actual_model_calls':0}
 (out/'build.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k not in ('render_sha256','source_sha256')}))
if __name__=='__main__':main()

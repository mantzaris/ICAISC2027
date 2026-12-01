#!/usr/bin/env python3
"""Regenerate the conceptual method figure; no result measurements are used."""
from pathlib import Path
import hashlib
import html
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'figures'
W, H = 1200, 960
items = []
def text(x, y, label, size=28, weight='normal', color='#243746', anchor='start'):
    items.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{html.escape(label)}</text>')
def box(x, y, w, h, title, lines=(), fill='#edf4f7', stroke='#356b83'):
    items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
    text(x+14,y+28,title,28,'bold')
    for i, line in enumerate(lines): text(x+14,y+55+i*24,line,27)
def arrow(x1,y1,x2,y2,color='#356b83',dash=False):
    items.append(f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{color}" stroke-width="2.5" fill="none" marker-end="url(#arrow)"'+(' stroke-dasharray="7,5"' if dash else '')+'/>')
def panel(y, label):
    items.append(f'<rect x="12" y="{y}" width="1176" height="290" rx="12" fill="#fff" stroke="#cdd7de"/>')
    text(32,y+33,label,29,'bold')

panel(12,'A  Fixed bodies and private local contexts')
box(35,70,315,170,'Platform A',('Sensor + radio','Private memory','Typed local plan','One actuator'))
box(465,70,290,128,'Frozen model',('Separate requests','Shared serving'))
box(840,70,320,170,'Platform B',('Fixed sensor B','Agent B + child','Same sensor identity','Physics continues'))
arrow(350,112,465,112); arrow(840,112,755,112)
arrow(840,218,350,218); text(595,252,'Delivered messages only',27,anchor='middle')
text(600,288,'No evaluator truth or future failures in actor contexts.',26,'bold','#9c423e','middle')
panel(328,'B  Offline evolution with a recovery coordinate')
box(35,392,205,112,'Mutation',('Protocol','Fixed model'))
box(275,392,205,112,'Rollouts',('4 fixed worlds','Quality C'))
box(515,392,205,112,'Cut probes',('2 snapshots','4 × 30 s'))
box(755,392,200,112,'Archive',('ρ and R','Quality ties'))
arrow(240,448,275,448); arrow(480,448,515,448); arrow(720,448,755,448)
for i in range(7):
    items.append(f'<path d="M{995+24*i},385 L{995+24*i},529 M995,{385+24*i} L1139,{385+24*i}" stroke="#356b83" stroke-width="1"/>')
text(1067,565,'Empty 6 × 6',26,anchor='middle')
text(45,559,'Parent → mutation → compile → evaluate → insert',27)
text(45,600,'Final selection uses validation. Ordinary QD substitutes role switching for R.',26)
panel(644,'C  A deadline cut limits independent evidence')
box(42,714,245,115,'Sensor 1',('Evidence e₁','Agent + child'))
box(395,714,245,115,'Sensor 2',('Evidence e₂','Distinct source'))
box(865,714,270,115,'Gateway',('Needs 2 sources','By deadline'))
arrow(287,772,395,772)
arrow(640,772,730,772)
items.append('<path d="M770,705 L770,842" stroke="#b44a41" stroke-width="5" stroke-dasharray="10,7"/>')
text(770,870,'Cut past deadline',27,'bold','#9c423e','middle')
text(49,917,'Software copies cannot create sensor sources or temporal paths.',27)
svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="960" viewBox="0 0 1200 960"><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10z" fill="#356b83"/></marker></defs><rect width="1200" height="960" fill="#fff"/><g font-family="DejaVu Sans, sans-serif">'+''.join(items)+'</g></svg>'
OUT.mkdir(exist_ok=True)
p = OUT/'fig01_method.svg'
p.write_text(svg)
for ext in ('pdf','png'):
    command = ['inkscape',str(p),f'--export-filename={OUT / (p.stem + "." + ext)}']
    if ext=='png': command.append('--export-width=2400')
    subprocess.run(command,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
manifest = {'kind':'conceptual_method_schematic','measured_results':False,'source':'analysis/plot_method.py','source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'input_plans':['methodological_plan.md','paper_figures_submission_plan.md'],'caption':'All panels are conceptual. The empty archive is illustrative, not a measured search. The evidence cut is a mathematical example, not a simulated outcome.','sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (p,OUT/'fig01_method.pdf',OUT/'fig01_method.png')}}
(OUT/'fig01_provenance.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))

#!/usr/bin/env python3
"""Verify the reviewed storyboard paper; not a new visual or raw-data audit."""
import argparse
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--local',action='store_true',help='Also check ignored rendered page files')
a=p.parse_args()
r=json.loads((ROOT/'manuscript/compact_storyboard_v3/visual_review.json').read_text())
if r['status']!='all_12_main_pages_supplement_and_storyboard_visually_reviewed':
    raise ValueError('No completed visual review')
for item in [*r['pdfs'],*r['bound_inputs']]:
    path=Path(item['path'])
    if path.is_absolute() or '..' in path.parts:
        raise ValueError('Unsafe artifact path')
    if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=item['sha256']:
        raise ValueError('Changed reviewed artifact: '+str(path))
if a.local:
    for kind in ['main','supplement']:
        for name,expected in r[kind+'_render_sha256'].items():
            if hashlib.sha256((ROOT/r[kind+'_render_directory']/name).read_bytes()).hexdigest()!=expected:
                raise ValueError('Changed render: '+name)
print(json.dumps({'status':'reviewed_storyboard_artifact_bindings_verified','main_pages':r['main_pages'],
                  'supplement_pages':r['supplement_pages'],'figure_page':r['storyboard_page'],
                  'local_renders_checked':a.local},indent=2))

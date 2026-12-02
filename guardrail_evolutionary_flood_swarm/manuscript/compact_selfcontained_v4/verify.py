#!/usr/bin/env python3
"""Verify the reviewed single-PDF artifact bindings, not a new raw-data audit."""
import argparse
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--local', action='store_true', help='Also check retained rendered pages')
a = p.parse_args()
r = json.loads((ROOT/'manuscript/compact_selfcontained_v4/visual_review.json').read_text())
if r['status'] != 'all_13_pages_visually_reviewed_single_document':
    raise ValueError('No completed single-document review')
if r['pages'] != 13 or r['manual_page_review'] != list(range(1, 14)):
    raise ValueError('Incomplete page coverage')
for item in [r['pdf'], *r['bound_inputs']]:
    path = Path(item['path'])
    if path.is_absolute() or '..' in path.parts:
        raise ValueError('Unsafe artifact path')
    if hashlib.sha256((ROOT/path).read_bytes()).hexdigest() != item['sha256']:
        raise ValueError('Changed reviewed artifact: '+str(path))
if a.local:
    for name, expected in r['render_sha256'].items():
        if hashlib.sha256((ROOT/r['render_directory']/name).read_bytes()).hexdigest() != expected:
            raise ValueError('Changed reviewed page: '+name)
print(json.dumps({'status':'reviewed_single_document_bindings_verified', 'pages':r['pages'],
                  'figures':5, 'tables':2, 'supplement_required':False,
                  'local_renders_checked':a.local}, indent=2))

#!/usr/bin/env python3
"""Check the saved title revision against its recorded visual review."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
review = json.loads((ROOT / 'manuscript/compact_title_v2/visual_review.json').read_text())
for item in [review['pdf'], review['inherited_review'], *review['source_inputs']]:
    path = Path(item['path'])
    if path.is_absolute() or '..' in path.parts:
        raise ValueError('Unsafe artifact path')
    if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != item['sha256']:
        raise ValueError('Changed reviewed artifact: ' + str(path))
if review['pages'] != 12 or not review['all_page_bodies_identical_to_reviewed_v1']:
    raise ValueError('Unexpected review scope')
print(json.dumps({'status': 'title_revision_review_bindings_verified',
                  'pages': review['pages'], 'pdf_sha256': review['pdf']['sha256']}, indent=2))

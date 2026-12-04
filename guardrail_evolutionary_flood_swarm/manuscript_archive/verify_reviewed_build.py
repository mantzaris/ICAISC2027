#!/usr/bin/env python3
"""Check that the retained PDF, source evidence, and reviewed pages have not changed.

This is a provenance guard, not a replacement for human/visual page inspection.
A rebuild changes the PDF hash and needs an explicitly refreshed review audit.
"""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
audit = json.loads((ROOT / 'manuscript/build_audit.json').read_text())
if audit.get('current_pdf_matches_current_source') is not True:
    raise SystemExit('Retained PDF has no current visual-review audit')
for relative, expected in audit['sha256'].items():
    path = ROOT / relative
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f'Reviewed build is stale: {relative}')
render = ROOT / audit['render_directory']
if len(audit['page_sha256']) != audit['pages']:
    raise SystemExit('Page-review count mismatch')
for name, expected in audit['page_sha256'].items():
    if hashlib.sha256((render / name).read_bytes()).hexdigest() != expected:
        raise SystemExit(f'Reviewed rendering changed: {name}')
info = subprocess.check_output(['pdfinfo', str(ROOT / 'manuscript/draft.pdf')], text=True)
actual_pages = next(int(line.split(':', 1)[1]) for line in info.splitlines() if line.startswith('Pages:'))
if actual_pages != audit['pages']:
    raise SystemExit('PDF page count changed')
print(f'Current reviewed development draft: {actual_pages} pages; {len(audit["sha256"])} file hashes and all page renders match.')

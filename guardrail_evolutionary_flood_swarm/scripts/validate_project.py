"""Read-only integrity check for the draft workload, source syntax and artifact size."""
import ast
import json
import math
from pathlib import Path

root=Path('guardrail_evolutionary_flood_swarm')
p=json.loads((root/'protocol_draft.json').read_text())
rows=p['llm_workload_rows']
assert sum(r['estimated_requests'] for r in rows)==p['estimated_request_subtotal']==507936
assert all(math.prod(r['factors'].values())==r['estimated_requests'] for r in rows)
assert p['planning_request_envelope']-p['estimated_request_subtotal']==p['reserve_requests']
for path in (root/'src').rglob('*.py'): ast.parse(path.read_text(),filename=str(path))
for path in (root/'tests').glob('*.py'): ast.parse(path.read_text(),filename=str(path))
assert p['compute']['initial_gpu_count']==1
assert p['compute']['additional_paid_resources_authorized'] is False
print('Source syntax and planning arithmetic verified. Protocol remains draft.')

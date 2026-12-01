#!/usr/bin/env python3
"""Generate manuscript facts only from the bounded-verification result manifest."""
from pathlib import Path
import hashlib
import json
ROOT = Path(__file__).resolve().parents[1]
p = ROOT/'data/manifests/theory_checks.json'
d = json.loads(p.read_text())
if d['status'] != 'bounded_correctness_checks_only':
    raise ValueError('Unexpected evidence status')
checks = d['credit_explorer']
if any(not row['complete_reachable_state_space'] for row in checks):
    raise ValueError('Incomplete explorer: manuscript statement must be revised')
for path, digest in d['source_sha256'].items():
    if hashlib.sha256((ROOT/path).read_bytes()).hexdigest() != digest:
        raise ValueError(f'Stale theory result for {path}; rerun checks before building the paper')
states=sum(row['states'] for row in checks)
violations=sum(row['violations'] for row in checks)
graphs=len(d['temporal_cases'])
agree=sum(row['oracle_matches'] for row in d['temporal_cases'])
mutant=d['timeout_refund_mutant']
if violations or agree!=graphs or mutant['violations']!=1:
    raise ValueError('Evidence changed: update interpretation rather than retaining passing prose')
text=(f'The bounded centralized authorization abstraction explored {states:,} reachable states across credit supplies $B=1,2,3,4$ and two hosts, with {violations} invariant violations in that abstraction. '
      f'The deliberately faulty timeout-refund variant produced a {len(mutant["counterexample"])}-transition counterexample: reservation, launch intent, then refund while a process remains potentially live. '
      f'Bitset reachability agreed with exhaustive path enumeration in all {agree} of {graphs} synthetic tiny graphs. '
      'These are correctness-fixture results, not service-performance measurements. The abstraction omits real process scheduling, journal storage failures, and distributed consensus. The registered common-trajectory controller comparison and selected-method fidelity matrices remain unexecuted; separate process and native development checks do not substitute for them.\n')
(ROOT/'manuscript/theory_results.tex').write_text(text)
manifest={'status':'bounded_correctness_only','source':'data/manifests/theory_checks.json','source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_code_sha256':d['source_sha256'],'outputs':['manuscript/theory_results.tex'],'aggregations':{'states':'sum credit_explorer[].states','violations':'sum credit_explorer[].violations','temporal_matches':'sum temporal_cases[].oracle_matches'}}
(ROOT/'manuscript/evidence_provenance.json').write_text(json.dumps(manifest,indent=2)+'\n')

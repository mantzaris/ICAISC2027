#!/usr/bin/env python3
"""Publish closed synthetic/API evidence and unlaunched accounting changes only."""
import hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];inputs={}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bind(relative,expected=None):
    path=ROOT/relative;actual=sha(path)
    if expected is not None and actual!=expected:raise ValueError('supplemental evidence changed: '+relative)
    inputs[relative]=actual;return json.loads(path.read_text()) if path.suffix=='.json' else None
def manifest(name):return bind('data/manifests/'+name)
synth=manifest('bootstrap_synthetic_calibration_v1.json');ties=manifest('bootstrap_margin_boundary_revision_v1.json');validation=manifest('bootstrap_calibration_validation_v1.json');wal=manifest('fixed_llm_tuning_wal_revision_v2.json');native=manifest('gazebo_host_removal_v4_independent_audit.json')
if synth['unique_random_datasets']!=1600 or len(synth['scenarios'])!=8 or synth['empirical_power_gate_satisfied'] or synth['held_out_outcomes_accessed']:raise ValueError('synthetic scope changed')
bind(synth['raw_result']['path'],synth['raw_result']['sha256'])
for row in synth['scenarios']:
    if row['unique_datasets']!=200:raise ValueError('Monte Carlo denominator changed')
    bind(row['raw_path'],row['raw_sha256'])
for path,digest in synth['source_sha256'].items():
    archived='analysis/bootstrap_calibration_v1_results/source/'+path
    if (ROOT/archived).exists():bind(archived,digest)
expected_coverage={'high_policy_variance':.885,'policy_only_uniform':.88,'classical_singleton':.89}
for row in synth['scenarios']:
    if row['id'] in expected_coverage and row['summaries'][0]['coverage_rate']!=expected_coverage[row['id']]:raise ValueError('reported synthetic coverage changed')
if sum(not r['arithmetic_boundary_passed'] for r in synth['deterministic_boundary_checks'])!=4:raise ValueError('historical arithmetic failures changed')
if ties['margin_tie_atol']!=8*math.ulp(1.) or len(ties['checks'])!=12 or not all(c['passed'] for c in ties['checks']):raise ValueError('tie convention changed')
if not all(c['interval_bitwise_unchanged'] for c in ties['checks'] if c['score_offset']==0):raise ValueError('tie repair changed intervals')
if validation['registered_estimator_qualification']!='unqualified_for_confirmatory_freeze' or ties['interval_method_changed'] or ties['registered_margins_changed']:raise ValueError('statistical qualification changed')
if wal['actual_model_calls'] or wal['scientific_outcomes_produced'] or not wal['new_capture_required'] or wal['automatic_retry']:raise ValueError('WAL scope changed')
archive=bind(wal['original_source_archive'],wal['original_source_archive_sha256'])
for row in archive.values():bind(row['archived_path'],row['sha256'])
for path,digest in wal['source_sha256'].items():bind(path,digest)
for path,digest in wal['unchanged_historical_inputs'].items():bind(path,digest)
bind(wal['tests']['path'],wal['tests']['sha256'])
if wal['tests']['count']!=20 or wal['tests']['status']!='passed':raise ValueError('WAL test scope changed')
if native['status']!='passed_independent_artifact_audit' or native['native_folders']!=5 or native['native_microsteps']!=2150 or native['full_fidelity_gate_passed']:raise ValueError('native API scope changed')
bind('analysis/audit_gazebo_host_removal_v4.py',native['auditor_sha256'])
bind(native['manifest'],native['manifest_sha256']);retained=bind(native['raw_inventory'],native['raw_inventory_sha256'])
for path,row in retained.items():
    if sha(ROOT/path)!=row['sha256']:raise ValueError('native raw inventory changed: '+path)
# Historical statistical sources are verified from their retained copy, never attributed to changing main.
statistical=r'''A closed synthetic sensitivity check generated 200 datasets in each of eight
hypothetical variance scenarios (1,600 total), using 60 paired blocks, two nested
realizations and five policies per stochastic method. Some nominal 95\% intervals
covered only 88--89\%; Monte Carlo precision is coarse at 200 datasets per scenario.
Margin translations reused those datasets, not additional replicates. These are
not empirical variance, power or joint-hypothesis results. Four constant-score
boundary cases exposed floating-point misclassification. A separate 12-case
regression preserves all original interval bits while treating differences within
$8\,\mathrm{ulp}(1)=1.78\times10^{-15}$ as equality; the scientific margins stay fixed.
This arithmetic repair does not fix undercoverage. The percentile estimator remains
unqualified for confirmatory freeze; original failures and exact source revisions
are retained.
'''
accounting=r'''The unlaunched tuning runner now reconciles durable submission/dispatch intents
with raw responses. Unresolved calls retain conservative attempted-request charges
and partial usage; they cannot produce a completion seal or an automatic retry.
Twenty CPU fixtures passed; no model outcome was produced. Original prepared
sources remain archived, and launch requires a fresh corrected-source capture.

Three additional Gazebo API checks verified native host removal during paused,
zero-time updates, including removal before the first step and removal of the last
host. Five native worlds retained 2,150 physical microsteps; surviving native states
matched the host-absent controls exactly. An independent artifact audit reconciles
all traces and hashes. These CPU capability checks add no selected-policy fidelity,
force-compliance, snapshot or field-validation result.
'''
outputs={}
for name,text in [('statistical_checks.tex',statistical),('accounting_native_checks.tex',accounting)]:
    path=ROOT/'manuscript'/name;path.write_text(text);outputs[str(path.relative_to(ROOT))]=sha(path)
provenance={'status':'closed_scoped_supplemental_evidence','confirmatory':False,'input_sha256':inputs,'writer_sha256':sha(__file__),'outputs':outputs,'limitations':['Historical synthetic calibration used independent between-method policy resampling; no new matched-factor analysis is claimed.','Changing main statistics/selection modules are not represented as covered by the historical source-bound checks.','Active descriptor and MAPPO outcomes were not read.','No native or model rerun by this writer; full fidelity remains open.']}
(ROOT/'manuscript/supplemental_evidence_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
print('Closed supplemental evidence verified; no outcomes or simulations generated.')

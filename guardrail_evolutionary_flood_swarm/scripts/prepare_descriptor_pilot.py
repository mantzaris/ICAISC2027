#!/usr/bin/env python3
"""Prepare source-bound descriptor declarations or post-completion edge commands.

This CPU-only tool never constructs a model backend and never launches an episode.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gprme.orchestration import (checked, checksum, once, read, reference, require,
    qualified_proposals, validate_panel_bank, validate_readiness, canonical_hash)

INDICES = [0,2,3,4,7,8,9,10,11,12,13,14,15,17,18,20,21,22,23]
AUDIT_SHA = '41a5ad6ea3fbef53b26626cb2131fa748fae2789656cb649ae4e00d77010fe06'
RESERVE_SHA = 'c84c48990caeb7c163c02a739df2040b6f0f5f915a875ae93d4b396e52b6266a'
REVISION = 'training_feedback_target_v5'
GIB = 1024 ** 3


def source_hashes():
    files = sorted((ROOT / 'src/gprme').glob('*.py')) + [ROOT / 'scripts/run_descriptor_search.py']
    return {str(p.relative_to(ROOT)): checksum(p) for p in files}


def resource_projection(candidate_count, measured_bytes, measured_gpu_seconds,
                        mappo_total_bytes, mappo_fast_hours, free_bytes):
    """Explicit conservative planning arithmetic, not physical upper bounds."""
    require(candidate_count > 0 and measured_bytes > 0 and measured_gpu_seconds > 0,
            'positive measured inputs required')
    require(mappo_total_bytes > 0 and mappo_fast_hours > 0, 'MAPPO forecast required')
    gpu_reservation = math.ceil(2 * measured_gpu_seconds)
    gpu_admission_cap = candidate_count * gpu_reservation
    # Four times an entire historical uncompressed panel; no gzip savings assumed.
    candidate_primary = 4 * measured_bytes
    candidate_with_backup = 2 * candidate_primary
    mappo_growth = math.ceil(mappo_total_bytes * (gpu_admission_cap / 3600) / mappo_fast_hours)
    minimum_free = 20 * GIB + candidate_with_backup + mappo_growth
    batch_required = 20 * GIB + candidate_count * candidate_with_backup + mappo_growth
    return dict(candidate_count=candidate_count, historical_candidate_bytes=measured_bytes,
        historical_candidate_gpu_seconds=measured_gpu_seconds,
        candidate_storage_multiplier=4, backup_multiplier=1,
        candidate_primary_bytes=candidate_primary,
        candidate_primary_plus_backup_bytes=candidate_with_backup,
        batch_primary_plus_backup_bytes=candidate_count * candidate_with_backup,
        candidate_reservation_seconds=gpu_reservation,
        gpu_budget_seconds=gpu_admission_cap,
        point_gpu_seconds=candidate_count * measured_gpu_seconds,
        mappo_primary_plus_backup_projection_bytes=mappo_total_bytes,
        mappo_fast_whole_run_hours=mappo_fast_hours,
        concurrent_mappo_growth_allowance_bytes=mappo_growth,
        base_reserve_bytes=20 * GIB, minimum_free_bytes=minimum_free,
        batch_required_free_bytes=batch_required, measured_free_bytes=free_bytes,
        storage_launch_admissible=free_bytes >= batch_required,
        maximum_new_runtime_requests=candidate_count * 8 * 96)


def criterion(path, value):
    return {'path': path, 'equals': value}


def check(path, *conditions):
    return {'receipt': reference(path), 'requirements': list(conditions)}


def prepare(out, run_directory):
    out, run_directory = Path(out).resolve(), Path(run_directory).resolve()
    require(ROOT / 'work' in run_directory.parents, 'execution must remain in project work')
    require(not run_directory.exists(), 'preparation cannot attach to existing execution')
    audit_path = ROOT / 'data/manifests/mutation_target_v5_independent_audit.json'
    reserve_path = ROOT / 'configs/development_request_reserve_v1.json'
    require(checksum(audit_path) == AUDIT_SHA, 'final independent mutation audit changed')
    require(checksum(reserve_path) == RESERVE_SHA, 'request allocation changed')
    audit = read(audit_path)
    selected, prior = qualified_proposals(reference(audit_path), REVISION)
    require([r['proposal_index'] for r in selected] == audit['eligible_proposal_indices'] == INDICES,
            'complete original eligible order required')
    require(len({r['genome_sha256'] for r in selected}) == 13, 'canonical child census changed')
    reserve = read(reserve_path)
    allocation = reserve['allocations'][0]
    require(allocation['id'] == 'descriptor_pilot_v1' and allocation['eligible_indices'] == INDICES
            and allocation['requests'] == 19 * 8 * 96, 'request reservation differs')
    bank_path = ROOT / 'configs/descriptor_pilot_v1_bank.json'
    panel_path = ROOT / 'configs/descriptor_pilot_v1_panel.json'
    common_path = ROOT / 'configs/development_banks.json'
    panel = read(panel_path)
    validate_panel_bank(panel, reference(bank_path), suite='PILOT', policy_seed=5100,
                        common_bank_reference=reference(common_path))
    runtime_path = ROOT / 'data/manifests/private_plan_v4_qualification_audit.json'
    timing_path = ROOT / 'data/manifests/timing_validation_v1_independent_audit.json'
    historical_path = ROOT / 'data/manifests/panel_integration_independent_audit.json'
    mappo_path = ROOT / 'data/manifests/mappo_performance_audit_forecast.json'
    historical, mappo = read(historical_path), read(mappo_path)
    old_result = Path(historical['raw_directory']) / 'result.json'
    require(checksum(old_result) == historical['result_sha256'], 'historical panel result changed')
    candidate = Path(read(old_result)['evaluations'][0]['directory'])
    inventory = {str(p.relative_to(candidate)): {'bytes': p.stat().st_size, 'sha256': checksum(p)}
                 for p in sorted(candidate.rglob('*')) if p.is_file()}
    resources = resource_projection(len(selected), sum(v['bytes'] for v in inventory.values()),
        historical['physical_rollout_costs']['gpu_seconds'],
        mappo['storage_projection']['dictionary_frames']['primary_plus_full_byte_copy_backup_bytes'],
        min(mappo['cost_projection']['dictionary_frames']['three_worker_five_whole_seed_two_wave_hours']),
        shutil.disk_usage(ROOT).free)
    resources.update(schema=1, status='measured_inputs_with_conservative_batch_local_projection',
        measured_utc=datetime.now(timezone.utc).isoformat(),
        historical_panel=reference(historical_path), historical_result=reference(old_result),
        historical_candidate_directory=str(candidate), historical_file_inventory=inventory,
        mappo_forecast=reference(mappo_path), request_reserve=reference(reserve_path),
        allocation_id=allocation['id'],
        limits=['Historical v3 panel is a planning reference, not a bound on new policy cost.',
          'Fourfold uncompressed storage and an equal full-copy backup are reserved; no gzip savings assumed.',
          'MAPPO growth is a linear whole-run forecast over the GPU admission budget, not a measured upper bound.',
          'Admission requires20GiB plus whole next-candidate primary/backup and full batch MAPPO growth allowance.',
          'A running candidate drains even on overrun;20GiB is not a guaranteed invariant after admission.',
          'This batch-local check does not establish space or time feasibility for the full study.'])
    once(out / 'resources.json', resources)
    hashes = source_hashes()
    base = dict(schema=1, status='prospectively_declared', run_kind='descriptor',
        confirmatory=False, automatic_launch=False, automatic_retry=False,
        method='DESCRIPTOR_PILOT', policy_seed=5100, operator_revision=REVISION,
        runtime_contract_revision='private_plan_v4', timing_mode='measured_wall_clock',
        source_sha256=hashes,
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        bank=reference(bank_path), bank_sha256=checksum(bank_path), common_bank=reference(common_path),
        panel_configuration=reference(panel_path), panel_configuration_sha256=canonical_hash(panel),
        execution_contract=panel['execution_contract'],
        local_model=reference(ROOT / 'data/manifests/local_model.json'),
        installation=reference(ROOT / 'data/manifests/local_installation.json'),
        serving_configuration=reference(ROOT / 'configs/serving_local_development.json'),
        mutation_audit=reference(audit_path), eligible_proposal_indices=INDICES,
        distinct_canonical_children=13, run_directory=str(run_directory),
        protocol=reference(ROOT / 'configs/descriptor_pilot_v1_protocol.json'),
        resources=reference(out / 'resources.json'),
        request_reserve=reference(reserve_path), allocation_id='descriptor_pilot_v1',
        maximum_new_runtime_requests=resources['maximum_new_runtime_requests'],
        budget_semantics='pre_candidate_admission_cap_one_candidate_overrun',
        gpu_budget_seconds=resources['gpu_budget_seconds'],
        candidate_reservation_seconds=resources['candidate_reservation_seconds'],
        minimum_free_bytes=resources['minimum_free_bytes'],
        calibrated_fallback=False, automatic_edge_expansion=False,
        prior_shared_mutation_qualification=prior)
    require(base['installation']['sha256'] == panel['execution_contract']['installation_sha256'],
            'installation differs from declared transport')
    ready = {k:base[k] for k in ('operator_revision','runtime_contract_revision','timing_mode','bank_sha256')}
    ready.update(schema=1, status='checksum_joined_development_readiness_not_confirmatory',
        source_sha256=hashes, scope='Source-bound common-panel development measurement only; live installation is reverified before dispatch.',
        checks={
          'runtime': check(runtime_path, criterion(['status'],'closed_v4_qualification_independently_audited'),
              criterion(['engineering_gate_passed'],True), criterion(['service_feasibility_passed'],True)),
          'timing': check(timing_path, criterion(['status'],'closed_fixed_policy_timing_panel_independently_reconciled'),
              criterion(['screen_passed'],False), criterion(['latency_calibrated_global'],False)),
          'resources': check(out/'resources.json', criterion(['storage_launch_admissible'],True),
              criterion(['maximum_new_runtime_requests'],14592)),
          'mutation': check(audit_path, criterion(['diversity_gate_passed'],True),
              criterion(['eligible_proposal_indices'],INDICES)),
          'requests': check(reserve_path, criterion(['allocations',0,'id'],'descriptor_pilot_v1'),
              criterion(['allocations',0,'requests'],14592), criterion(['allocations',0,'eligible_indices'],INDICES))},
        limits=['Runtime feasibility is measured for the seed genome under earlier pinned sources; evolved children are unmeasured.',
          'The failed timing-equivalence screen requires measured wall-clock; it is not a positive calibrated-timing receipt.',
          'Source hashes bind this exact prospective implementation; CPU contract tests are not efficacy evidence.',
          'No full study, descriptor adequacy, comparator superiority, or confirmatory readiness is asserted.'])
    once(out / 'readiness.json', ready)
    base['readiness'] = reference(out / 'readiness.json')
    validate_readiness(base, hashes)
    once(out / 'eligible_proposals.json', selected)
    once(out / 'execution.json', base)
    receipt = dict(schema=1, status='offline_descriptor_preparation_completed_no_launch',
        actual_model_requests=0, preparer_sha256=checksum(__file__),
        execution=reference(out/'execution.json'), readiness=reference(out/'readiness.json'),
        resources=reference(out/'resources.json'), eligible_proposals=reference(out/'eligible_proposals.json'),
        prospective_observations=19, distinct_canonical_children=13,
        launch_command=f'.venv/bin/python scripts/run_descriptor_search.py --config {out / "execution.json"} --stage descriptor --execute',
        edge_preparation_command=f'.venv/bin/python scripts/prepare_descriptor_pilot.py --edge-launch {out / "execution.json"} --out {out / "post_completion"}')
    once(out / 'preparation.json', receipt)
    return receipt


def prepare_edges(launch_path, out):
    """Bind the future result SHA in a NEW declaration; leave launch bytes intact."""
    launch_path, out = Path(launch_path).resolve(), Path(out).resolve()
    launch = read(launch_path)
    require(launch['run_kind'] == 'descriptor', 'descriptor launch required')
    run = Path(launch['run_directory'])
    pilot_path = run / 'pilot/result.json'
    pilot = read(pilot_path)
    require(pilot['status'] == 'completed_actual_descriptor_pilot' and pilot['identity'] == launch,
            'complete matching descriptor pilot required')
    require(not pilot['costs']['unknown'], 'unknown physical work prevents edge declaration')
    require([v['proposal_index'] for v in pilot['observations']] == INDICES,
            'complete original proposal order required')
    cfg = dict(launch, run_kind='freeze-edges', descriptor_result=reference(pilot_path),
        edge_output=str(out/'empirical_edges.json'), parent_launch=reference(launch_path))
    once(out / 'edge_execution.json', cfg)
    # Execute the captured launcher and modules even if main changes after the run.
    command = ['env', 'GPRME_FROZEN_LAUNCH='+str(run), 'GPRME_PROJECT_ROOT='+str(ROOT),
        'PYTHONPATH='+str(run/'source'), 'PYTHONDONTWRITEBYTECODE=1', str(ROOT/'.venv/bin/python'),
        str(run/'run_descriptor_search.py'), '--config', str(out/'edge_execution.json'),
        '--stage', 'freeze-edges', '--execute']
    import shlex
    receipt = dict(status='post_completion_cpu_edge_declaration_no_launch', actual_model_requests=0,
        declaration=reference(out/'edge_execution.json'), command=shlex.join(command))
    once(out / 'edge_preparation.json', receipt)
    return receipt


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--run-directory',type=Path)
    parser.add_argument('--edge-launch',type=Path)
    args=parser.parse_args()
    if args.edge_launch:
        result=prepare_edges(args.edge_launch,args.out)
    else:
        if args.run_directory is None: parser.error('--run-directory is required for prospective preparation')
        result=prepare(args.out,args.run_directory)
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()

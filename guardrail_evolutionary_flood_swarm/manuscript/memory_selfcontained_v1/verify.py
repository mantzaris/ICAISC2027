#!/usr/bin/env python3
"""Verify reviewed paper bindings and aggregate arithmetic; not a new raw-data audit."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def read(path):
    return json.loads(Path(path).read_text())

def checked(ref):
    p = Path(ref['path'])
    if p.is_absolute() or '..' in p.parts:
        raise ValueError('Unsafe artifact path')
    if sha(ROOT / p) != ref['sha256']:
        raise ValueError('Changed reviewed artifact: ' + str(p))
    return ROOT / p

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local', action='store_true', help='Also verify retained renders and complete run census')
    args = parser.parse_args()
    review = read(HERE / 'visual_review.json')
    assert review['status'] == 'all_pages_visually_reviewed_single_document'
    assert review['manual_page_review'] == list(range(1, review['pages'] + 1))
    checked(review['pdf'])
    for item in review['bound_inputs']:
        checked(item)
    result = read(ROOT / 'data/manifests/memory_study_results_v1.json')
    assert result['status'] == 'all_72_rows_independently_audited'
    assert not result['confirmatory'] and result['new_training_transitions'] == 0
    rows = result['records']
    assert len(rows) == 72
    assert len({(x['world_id'], x['generation_repeat'], x['condition']) for x in rows}) == 72
    for arm, summary in result['summary'].items():
        selected = [x for x in rows if x['condition'] == arm]
        assert len(selected) == 18
        assert all(x['completion'] == x['weighted_numerator'] / x['weighted_denominator'] for x in selected)
        worlds = sorted({x['world_id'] for x in selected})
        assert len(worlds) == 6
        means = [fmean(x['completion'] for x in selected if x['world_id'] == w) for w in worlds]
        assert math.isclose(fmean(means), summary['mean_completion'], abs_tol=1e-14)
        assert sum(x['costs']['requests'] for x in selected) == summary['requests']
    for contrast in result['contrasts']:
        arm = contrast['comparison'].removeprefix('evidence_sets minus ')
        pairs = contrast['paired_world_repeat_differences']
        assert len(pairs) == 18
        for pair in pairs:
            block = {x['condition']:x for x in rows if x['world_id'] == pair['world'] and x['generation_repeat'] == pair['repeat']}
            assert math.isclose(block['evidence_sets']['completion'] - block[arm]['completion'], pair['difference'], abs_tol=1e-14)
        assert math.isclose(fmean(x['difference'] for x in pairs), contrast['mean_difference'], abs_tol=1e-14)
    assert result['physical_costs_total']['attempts'] == 76
    assert result['physical_costs_total']['requests'] == 6926
    assert result['actual_model_calls'] == 6559
    assert sum(v['memory_counts']['joint_complete_weight_advantage_opportunities'] for v in result['summary'].values()) == 0
    if args.local:
        for name, expected in review['render_sha256'].items():
            assert sha(ROOT / review['render_directory'] / name) == expected
        census = read(ROOT / 'work/memory_reporting_v1/run1/resource_census.json')
        for row in census['inventory']:
            p = ROOT / row['path']
            assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256']
        assert sum(x['bytes'] for x in census['inventory']) == census['primary_bytes']
    print(json.dumps({'status':'reviewed_paper_bindings_and_aggregate_arithmetic_verified',
                      'pages':review['pages'],'figures':5,'tables':3,'equations':7,
                      'memory_primary_episodes':72,'physical_attempts':76,
                      'supplement_required':False,'local_census_and_renders_checked':args.local}, indent=2))

if __name__ == '__main__':
    main()

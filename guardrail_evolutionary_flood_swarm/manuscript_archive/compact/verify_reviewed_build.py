#!/usr/bin/env python3
"""Verify saved review/artifact bindings; this does not perform visual inspection."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(relative):
    return json.loads((ROOT / relative).read_text())

def require(condition, message):
    if not condition:
        raise ValueError(message)

def verify_reference(reference):
    relative = Path(reference['path'])
    require(not relative.is_absolute() and '..' not in relative.parts, 'Unsafe reference')
    require(digest(ROOT / relative) == reference['sha256'], f'Changed artifact: {relative}')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--include-local-evidence', action='store_true',
                        help='Also verify ignored final page renders and detailed local census')
    args = parser.parse_args()
    review = load('manuscript/compact/visual_review.json')
    require(review['status'] == 'all_final_pages_and_four_publication_figures_visually_reviewed',
            'No completed manual visual review')
    require(review['pages'] == 12 and review['reviewed_pages'] == list(range(1, 13)),
            'Incomplete page review')
    verify_reference(review['pdf'])
    for reference in review['bound_inputs']:
        verify_reference(reference)
    results = load('data/manifests/compact_study_results_v1.json')
    require(results['status'] == 'all_scoped_rows_independently_audited_and_descriptively_analyzed',
            'Incomplete audited experiment matrix')
    require(results['confirmatory'] is False, 'Scope mismatch')
    require([results[k] for k in ('validation_rows', 'evaluation_rows',
                                 'executed_evaluation_episodes', 'data_unavailable_rows')]
            == [32, 148, 145, 3], 'Unexpected outcome inventory')
    canonical = hashlib.sha256(json.dumps(results, sort_keys=True,
                                         separators=(',', ':')).encode()).hexdigest()
    manifest = load('figures/compact_publication_v3/figure_manifest.json')
    require(canonical == manifest['source_result_sha256'] == review['canonical_results_sha256'],
            'Figure/result binding mismatch')
    require(manifest['tables'] == load('figures/compact_publication_v3/tables.json'),
            'Table manifest mismatch')
    require(len(manifest['figures']) == 4, 'Expected four final publication figures')
    for row in manifest['figures']:
        for suffix in ('pdf', 'png'):
            verify_reference({'path': 'figures/compact_publication_v3/' + row['name'] + '.' + suffix,
                              'sha256': row[suffix + '_sha256']})
    require(not any('Overfull' in x or 'undefined' in x for x in review['latex_warnings']),
            'Unresolved LaTeX issue')
    if args.include_local_evidence:
        for name, expected in review['render_sha256'].items():
            require(digest(ROOT / review['render_directory'] / name) == expected,
                    f'Changed reviewed page render: {name}')
        census = load('data/manifests/compact_resource_census_v1.json')['detailed_census']
        require(digest(Path(census['path'])) == census['sha256'], 'Changed detailed resource census')
        original = load('figures/compact_study_v1/tables.json')
        def numerical_rows(table):
            return [{k: v for k, v in r.items() if k != 'method'} for r in table['core_results']]
        require(numerical_rows(original) == numerical_rows(manifest['tables']),
                'Publication table changed frozen numerical results')
    completion_path = ROOT / 'data/manifests/compact_study_complete_v1.json'
    if completion_path.exists():
        completion = json.loads(completion_path.read_text())
        require(completion['compact_study_complete'] is True
                and completion['original_confirmatory_study_complete'] is False, 'Completion scope mismatch')
        for reference in completion['final_artifact_references']:
            verify_reference(reference)
    print(json.dumps({'status': 'reviewed_compact_artifact_bindings_verified',
                      'pages': 12, 'figures': 4, 'tables': 2,
                      'local_evidence_checked': args.include_local_evidence,
                      'pdf_sha256': review['pdf']['sha256'],
                      'note': 'Hash verification preserves a recorded manual review; it is not a new visual or raw-data audit.'}, indent=2))

if __name__ == '__main__':
    main()

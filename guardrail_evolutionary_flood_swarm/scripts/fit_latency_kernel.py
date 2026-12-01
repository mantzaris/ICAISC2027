#!/usr/bin/env python3
"""Fit immutable measured runtime kernels from fixed development pilots; no model calls."""
import argparse
import hashlib
import json
from pathlib import Path
from gprme.schema import canonical
from gprme.timing import fit_kernel


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='append',required=True,type=Path)
    parser.add_argument('--spec',type=Path,default=Path('configs/calibrated_inference_v1.json'))
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--supplement',type=Path)
    parser.add_argument('--supplement-spec',type=Path,default=Path('configs/calibrated_inference_supplement_v1.json'))
    args=parser.parse_args()
    spec=json.loads(args.spec.read_text());fit=spec['fit']
    if spec['schema']!='calibrated_inference_protocol_v1' or spec['confirmatory'] is not False:
        raise ValueError('expected prospective development calibration specification')
    if len({p.resolve() for p in args.run})!=len(args.run):raise ValueError('duplicate fit directory')
    seeds=set()
    for directory in args.run:
        manifest=json.loads((directory/'manifest.json').read_text());run=manifest['arguments']
        if (run['seed'] not in fit['accepted_world_seeds'] or run['bodies']!=fit['accepted_bodies'] or
                run['regime']!=fit['accepted_regime'] or manifest['installation_sha256']!=spec['installation_sha256']):
            raise ValueError('pilot differs from fixed fit world/installation specification')
        if run['seed'] in seeds:raise ValueError('duplicate fit world; attempts must be specified prospectively')
        seeds.add(run['seed'])
    if seeds!=set(fit['accepted_world_seeds']):raise ValueError('all fixed fit worlds required')
    directories=list(args.run)
    supplement_pin=None
    if args.supplement is not None:
        extra=json.loads(args.supplement_spec.read_text())
        extra_sha=hashlib.sha256(args.supplement_spec.read_bytes()).hexdigest()
        if extra['runtime']['model_contract_sha256']!=hashlib.sha256(args.spec.read_bytes()).hexdigest():
            raise ValueError('supplement/base calibration specification mismatch')
        manifest=json.loads((args.supplement/'manifest.json').read_text())
        workload_path=args.supplement/'workload.jsonl'
        workload_sha=hashlib.sha256(workload_path.read_bytes()).hexdigest()
        info=manifest['calibration_workload']
        if (info['kind']!='latency_supplement_v1' or info['spec_sha256']!=extra_sha or
                info['workload_sha256']!=workload_sha or manifest['artifact_sha256']['workload.jsonl']!=workload_sha):
            raise ValueError('supplement workload/specification provenance mismatch')
        entries=[json.loads(line) for line in workload_path.read_text().splitlines()]
        if len(entries)!=extra['requests'] or [e['request_id'] for e in entries]!=[f'r-{i+1}' for i in range(extra['requests'])]:
            raise ValueError('supplement differs from bounded fixed request list')
        from gprme.schema import digest
        raw_path=args.supplement/'model_raw.stream.jsonl'
        raw=[json.loads(line) for line in raw_path.read_text().splitlines()]
        if len(raw)!=len(entries):raise ValueError('supplement raw/workload count mismatch')
        by_id={e['request_id']:e for e in entries}
        expected_sources={hashlib.sha256((d/'manifest.json').read_bytes()).hexdigest() for d in args.run}
        for record in raw:
            e=by_id[record['request_id']]
            if (record.get('workload_entry_sha256')!=digest(e) or
                    record.get('calibration_context_class')!=e['context_class'] or
                    digest(record['context'])!=e['context_sha256'] or
                    record['local_prompt_tokens']!=e['known_prompt_tokens'] or
                    not e['lower']<=e['known_prompt_tokens']<e['upper'] or
                    e['source']['manifest_sha256'] not in expected_sources):
                raise ValueError('supplement source/context/token provenance mismatch')
        directories.append(args.supplement)
        supplement_pin={'spec_path':str(args.supplement_spec.resolve()),'spec_sha256':extra_sha,
                        'manifest_sha256':hashlib.sha256((args.supplement/'manifest.json').read_bytes()).hexdigest()}
    kernel=fit_kernel(directories,spec['serving_contract'],namespace=spec['namespace'],
        bucket_edges=tuple(fit['prompt_bucket_edges']),minimum_per_bucket=fit['minimum_responses_per_bucket'])
    document=kernel.document()
    document['fit_spec']={'path':str(args.spec.resolve()),'sha256':hashlib.sha256(args.spec.read_bytes()).hexdigest()}
    document['supplement']=supplement_pin
    document['fitter_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    document['timing_source_sha256']=hashlib.sha256(Path(__import__('gprme.timing',fromlist=['']).__file__).read_bytes()).hexdigest()
    kernel=type(kernel)(canonical(document));kernel.write(args.out)
    print(json.dumps({'path':str(args.out.resolve()),'sha256':kernel.sha256,
        'evidence_class':document['evidence_class'],
        'bucket_counts':{b['id']:len(b['service_seconds']) for b in document['buckets']},
        'exclusions':document['exclusions'],'validation':document['validation']},indent=2))


if __name__=='__main__':main()

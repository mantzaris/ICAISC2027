#!/usr/bin/env python3
"""Check, perform the one authorized panel draw, or replay its durable intent."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from gprme import panel_assignment as implementation
if Path(implementation.__file__).resolve()!=ROOT/'src/gprme/panel_assignment.py':
    raise RuntimeError('panel replay import shadowed its exact source directory')
read,validate_declaration,draw,replay,reference=(getattr(implementation,name) for name in ('read','validate_declaration','draw','replay','reference'))

def main():
    p=argparse.ArgumentParser();p.add_argument('--declaration',type=Path,required=True)
    p.add_argument('--stage',choices=('check','draw','replay','verify'),default='check');p.add_argument('--execute',action='store_true');args=p.parse_args()
    declaration=read(args.declaration)
    if args.stage=='check':
        validate_declaration(declaration);print(json.dumps({'status':'declaration_verified_no_draw','entropy_draws':0,'actual_model_requests':0}));return
    if declaration['evidence_class']!='prospective_randomized_assignment':raise ValueError('CLI cannot turn synthetic fixtures into scientific assignments')
    output=Path(declaration['output_directory'])
    if args.stage=='draw':
        if not args.execute:raise ValueError('explicit --execute required for the coordinator-approved single entropy draw')
        result=draw(args.declaration)
    else:
        if args.stage=='verify' and not (output/'assignment.json').exists():raise ValueError('verification cannot create a missing assignment; use explicit replay')
        result=replay(output,create_missing=args.stage=='replay')
    print(json.dumps({'status':result['status'],'assignment':reference(output/'assignment.json'),'panel_ids':list(result['panels']),'actual_model_requests':0,'entropy_draws_in_this_invocation':1 if args.stage=='draw' else 0}))
if __name__=='__main__':main()

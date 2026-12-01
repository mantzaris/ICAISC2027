#!/usr/bin/env python3
"""Analyze an explicitly supplied sealed matrix; never execute or freeze jobs."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from gprme.aggregate import analyze,selection_receipt,read
from gprme.schema import canonical

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--index',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--synthetic-fixture',action='store_true',help='Requires explicitly synthetic plan; never marks confirmatory evidence')
    args=parser.parse_args();plan=read(args.plan)
    if plan.get('launcher_sha256')!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
        raise ValueError('prospectively pinned analysis launcher differs')
    fn=selection_receipt if plan.get('stage')=='validation_selection' else analyze
    result=fn(args.plan,args.index,fixture=args.synthetic_fixture)
    raw=(canonical(result)+'\n').encode();args.output.parent.mkdir(parents=True,exist_ok=True)
    try:
        with args.output.open('xb') as stream:
            stream.write(raw);stream.flush();__import__('os').fsync(stream.fileno())
    except FileExistsError:
        if args.output.read_bytes()!=raw:raise ValueError('immutable analysis output differs')
    print(json.dumps({'output':str(args.output.resolve()),'sha256':hashlib.sha256(raw).hexdigest(),
                     'evidence_class':result['evidence_class'],'actual_model_requests':0}))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Replay retained calibration bytes with an isolated regular-package anchor."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def prepare(capture,destination):
    spec=json.loads((capture/'declaration.json').read_text());result=json.loads((capture/'result.json').read_text())
    if sha(capture/'declaration.json')!=result['spec_sha256']:raise ValueError('retained declaration changed')
    if spec['source_sha256']!=result['source_sha256']:raise ValueError('retained source manifest differs')
    for name,digest in spec['source_sha256'].items():
        relative=Path(name)
        if relative.is_absolute() or '..' in relative.parts:raise ValueError('unsafe retained source path')
        source=capture/'source'/relative
        if sha(source)!=digest:raise ValueError('retained source changed: '+name)
        target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    # New temporary anchor only: immutable original capture remains untouched.
    anchor=destination/'src/gprme/__init__.py'
    if anchor.exists():raise ValueError('unexpected historical package anchor')
    anchor.write_text('"""Temporary regular-package anchor for exact historical numerical replay."""\n')
    return spec

BOOTSTRAP=r"""
import hashlib,json,runpy,sys
from pathlib import Path
root,capture,output=map(Path,sys.argv[1:4]);verify_only=sys.argv[4]=='verify'
sys.path.insert(0,str(root/'src'))
import gprme.statistics,gprme.search
spec=json.loads((capture/'declaration.json').read_text());checks=[]
for module,name in ((gprme.statistics,'src/gprme/statistics.py'),(gprme.search,'src/gprme/search.py')):
    actual=Path(module.__file__).resolve();expected=(root/name).resolve()
    if actual!=expected:raise RuntimeError('historical import shadowed: '+str(actual))
    digest=hashlib.sha256(actual.read_bytes()).hexdigest()
    if digest!=spec['source_sha256'][name]:raise RuntimeError('historical import hash changed')
    checks.append({'module':module.__name__,'sha256':digest,'path_matches_temporary_verified_copy':True})
print(json.dumps({'status':'historical_imports_verified','imports':checks,'verify_only':verify_only}),flush=True)
if not verify_only:
    sys.argv=[str(root/'analysis/calibrate_crossed_bootstrap.py'),'--spec',str(capture/'declaration.json'),'--output',str(output)]
    runpy.run_path(sys.argv[0],run_name='__main__')
"""
def verify_or_run(capture,destination,output,verify_only):
    prepare(capture,destination)
    command=[sys.executable,'-I','-B','-c',BOOTSTRAP,str(destination.resolve()),str(capture.resolve()),str(output.resolve()),'verify' if verify_only else 'run']
    return subprocess.run(command,check=True,text=True,capture_output=verify_only)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path,required=True);parser.add_argument('--output',type=Path);parser.add_argument('--verify-only',action='store_true');args=parser.parse_args()
    if not args.verify_only and args.output is None:raise ValueError('new exclusive output required for replay')
    if args.output is not None and args.output.exists():raise ValueError('replay output exists; never overwrite')
    with tempfile.TemporaryDirectory(prefix='bootstrap-replay-',dir=ROOT/'work') as folder:
        result=verify_or_run(args.capture,Path(folder),args.output or Path(folder)/'unused',args.verify_only)
        if args.verify_only:print(result.stdout,end='')
if __name__=='__main__':main()

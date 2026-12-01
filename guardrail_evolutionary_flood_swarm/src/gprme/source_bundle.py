"""Fail-closed immutable Python source capture during collaborative development."""
import hashlib
import json
import os
from pathlib import Path


def capture_source(project,destination):
    project=Path(project);destination=Path(destination);package=project/'src/gprme'
    destination.mkdir(parents=True,exist_ok=False)
    files=sorted(package.glob('*.py'))
    original={p.name:p.read_bytes() for p in files}
    hashes={name:hashlib.sha256(data).hexdigest() for name,data in original.items()}
    evidence={'status':'capturing','source_root':str(package.resolve()),'sha256':hashes}
    # Record selected bytes before imports or compilation can fail.
    record=destination/'capture.json'
    def publish():
        temp=record.with_suffix('.tmp')
        with temp.open('w') as f:json.dump(evidence,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        temp.replace(record)
    publish()
    target=destination/'gprme';target.mkdir()
    try:
        for name,data in original.items():
            with (target/name).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
            compile(data,str(target/name),'exec')
        current={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(package.glob('*.py'))}
        if current!=hashes:raise RuntimeError('source changed during capture; no experiment may start from this bundle')
        evidence['status']='verified_immutable_source'
    except BaseException as error:
        evidence.update(status='capture_failed',error={'type':type(error).__name__,'message':str(error)})
        publish();raise
    publish()
    return hashes

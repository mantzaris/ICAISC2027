#!/usr/bin/env python3
"""Archive an explicit closed-evidence inventory while unrelated live jobs continue."""
import argparse,hashlib,json,os,shutil,tarfile
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        while chunk:=f.read(8*1024*1024):h.update(chunk)
    return h.hexdigest()
def inventory(paths):
    files={}
    for relative in paths:
        p=ROOT/relative
        if Path(relative).is_absolute() or '..' in Path(relative).parts or not p.exists() or p.is_symlink():raise ValueError('unsafe/missing input '+relative)
        selected=sorted(p.rglob('*')) if p.is_dir() else [p]
        for f in selected:
            if f.is_symlink():raise ValueError('symlink in closed evidence '+str(f))
            if f.is_file():
                key=str(f.relative_to(ROOT));files[key]={'path':key,'bytes':f.stat().st_size,'sha256':sha(f)}
    return [files[k] for k in sorted(files)]
def write(path,value):
    with Path(path).open('x') as f:json.dump(value,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--selection',type=Path,required=True);args=parser.parse_args()
    spec=json.loads(args.selection.read_text())
    if spec['schema']!='closed_evidence_backup_selection_v1' or not spec['closed_inputs']:raise ValueError('explicit closed inventory required')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');out=ROOT/'work/verified_backups';out.mkdir(exist_ok=True)
    archive=out/('closed-evidence-'+stamp+'.tar.gz');manifest_path=out/('closed-evidence-'+stamp+'.json')
    manifest={'schema':1,'created_utc':stamp,'selection_sha256':sha(args.selection),'selection':spec,'archive':str(archive.relative_to(ROOT)),'status':'started','scope':'Second copy on the same filesystem; not off-device disaster recovery. Selected closed inputs only; active training and server logs explicitly excluded.'}
    try:
        files=inventory(spec['closed_inputs']);total=sum(r['bytes'] for r in files)
        if shutil.disk_usage(ROOT).free-total<spec['minimum_free_bytes']:raise RuntimeError('insufficient disk reserve for worst-case uncompressed copy')
        with tarfile.open(archive,'x:gz') as tar:
            for row in files:
                p=ROOT/row['path'];tar.add(p,arcname=row['path'],recursive=False)
        with tarfile.open(archive,'r:gz') as tar:
            members=tar.getmembers()
            if [m.name for m in members]!=[r['path'] for r in files]:raise ValueError('archive inventory mismatch')
            for member,row in zip(members,files):
                h=hashlib.sha256()
                with tar.extractfile(member) as f:
                    while chunk:=f.read(8*1024*1024):h.update(chunk)
                if member.size!=row['bytes'] or h.hexdigest()!=row['sha256']:raise ValueError('archive bytes differ '+member.name)
        if inventory(spec['closed_inputs'])!=files:raise ValueError('source inventory changed during backup; retained archive is not verified')
        manifest.update(status='every_member_verified_and_sources_stable',archive_sha256=sha(archive),archive_bytes=archive.stat().st_size,source_bytes=total,file_count=len(files),files=files)
    except BaseException as error:
        manifest.update(status='requires_inspection',failure={'type':type(error).__name__,'message':str(error)});write(manifest_path,manifest);raise
    write(manifest_path,manifest)
    compact={k:v for k,v in manifest.items() if k not in ('files','selection')};compact.update(detailed_manifest=str(manifest_path.relative_to(ROOT)),detailed_manifest_sha256=sha(manifest_path))
    write(ROOT/'data/manifests'/('closed_evidence_backup_'+stamp+'.json'),compact)
    print(json.dumps(compact,indent=2),flush=True)
if __name__=='__main__':main()

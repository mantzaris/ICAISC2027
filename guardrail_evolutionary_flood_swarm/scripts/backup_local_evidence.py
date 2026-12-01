#!/usr/bin/env python3
"""Make and verify a dated same-filesystem raw-evidence archive; never delete inputs."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tarfile

PROJECT = Path(__file__).resolve().parents[1]
SOURCES = ['work/local_pilot', 'work/local_gpu_setup', 'work/strict_plan_schema', 'work/genome_token_preflight', 'work/classical_feasibility', 'work/mutation_settlement_draft', 'work/gateway_503_draft', 'work/timing_prompt_revision', 'work/historical_source', 'work/reference_checks', 'work/cli_failure_fix_smoke']

def digest(stream):
    h = hashlib.sha256()
    while block := stream.read(8 * 1024 * 1024): h.update(block)
    return h.hexdigest()

def main():
    state_path = PROJECT / 'work/local_gpu_setup/server.json'
    if state_path.exists():
        state = json.loads(state_path.read_text())
        proc = Path('/proc') / str(state['pid'])
        if proc.exists() and (proc/'cmdline').read_bytes():
            raise RuntimeError('stop the identity-verified project server before archiving its final logs')
    for path in (PROJECT/'work/local_pilot').glob('*/manifest.json'):
        if json.loads(path.read_text()).get('status') == 'running':
            raise RuntimeError('active/incomplete stage must be audited before backup: '+str(path))
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    destination = PROJECT/'work/verified_backups'; destination.mkdir(exist_ok=True)
    archive = destination / ('local-evidence-'+stamp+'.tar.gz')
    files = sorted(p for relative in SOURCES for p in (PROJECT/relative).rglob('*') if p.is_file())
    rows = []
    with tarfile.open(archive, 'x:gz') as tar:
        for path in files:
            if path.is_symlink(): raise ValueError('unexpected symlink in raw evidence')
            relative = str(path.relative_to(PROJECT))
            with path.open('rb') as stream: sha = digest(stream)
            rows.append({'path':relative, 'bytes':path.stat().st_size, 'sha256':sha})
            tar.add(path, arcname=relative, recursive=False)
    with tarfile.open(archive, 'r:gz') as tar:
        members = tar.getmembers()
        if [m.name for m in members] != [row['path'] for row in rows]: raise ValueError('archive inventory mismatch')
        for member, row in zip(members, rows):
            with tar.extractfile(member) as stream:
                if member.size != row['bytes'] or digest(stream) != row['sha256']:
                    raise ValueError('archive member checksum mismatch: '+member.name)
    with archive.open('rb') as stream: archive_sha = digest(stream)
    manifest = {'schema':1, 'created_utc':stamp, 'status':'every_archive_member_verified',
        'scope':'Same filesystem second copy only; no off-device/disaster-recovery backup. Model weights, environment and caches excluded.',
        'archive':str(archive.relative_to(PROJECT)), 'archive_sha256':archive_sha,
        'archive_bytes':archive.stat().st_size, 'source_bytes':sum(row['bytes'] for row in rows),
        'file_count':len(rows), 'files':rows}
    detailed = destination / ('local-evidence-'+stamp+'.json')
    detailed.write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n')
    compact = {k:v for k,v in manifest.items() if k != 'files'}
    compact.update(detailed_manifest=str(detailed.relative_to(PROJECT)), detailed_manifest_sha256=hashlib.sha256(detailed.read_bytes()).hexdigest())
    (PROJECT/'data/manifests/local_evidence_backup.json').write_text(json.dumps(compact, indent=2, sort_keys=True)+'\n')
    print(json.dumps(compact, indent=2))

if __name__ == '__main__': main()

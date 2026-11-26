"""Check tracked reproduction inputs and all reachable Git history.

This filesystem/Git audit needs no GPU, raw runs, or generated analysis tables.
"""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = Path(subprocess.check_output(
    ['git', 'rev-parse', '--show-toplevel'], cwd=ROOT, text=True).strip())


def git(*args, data=None):
    return subprocess.check_output(['git', *args], cwd=REPO, input=data)


def ignored(paths):
    if not paths:
        return []
    process = subprocess.run(
        ['git', 'check-ignore', '-v', '--no-index', '--stdin', '-z'], cwd=REPO,
        input=b'\0'.join(p.encode() for p in paths) + b'\0', stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=False)
    assert process.returncode in (0, 1), process.stderr.decode()
    fields = process.stdout.split(b'\0')[:-1]
    assert len(fields) % 4 == 0
    # check-ignore reports matching negations as well as exclusions.
    return [fields[i + 3].decode() for i in range(0, len(fields), 4)
            if not fields[i + 2].startswith(b'!')]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    tracked = {p.decode() for p in git('ls-files', '-z').split(b'\0') if p}
    assert not ignored(sorted(tracked)), 'Ignored build/bulk files are still tracked'
    prefix = str(ROOT.relative_to(REPO)) + '/'
    original = json.loads((ROOT / 'preregistration.json').read_text())
    followup = json.loads((ROOT / 'followup/protocol.json').read_text())
    frozen = {**original['model_file_sha256'], **followup['resource_sha256'],
              **followup['code_hashes'], **followup['analysis_hashes']}
    for relative, expected in frozen.items():
        assert prefix + relative in tracked, ('Missing frozen input', relative)
        assert digest(ROOT / relative) == expected, ('Changed frozen input', relative)
    for relative in original['file_sha256']:
        assert prefix + relative in tracked, ('Missing original reproduction file', relative)
    source = hashlib.sha256()
    for path in sorted((ROOT / 'src').glob('*.py')):
        source.update(path.name.encode())
        source.update(path.read_bytes())
    assert source.hexdigest() == original['source_sha256']
    assert digest(ROOT / 'followup/results/development_replay.json') == followup['development_replay_sha256']

    # Removing a file only from HEAD does not prevent its older versions uploading.
    objects = git('rev-list', '--objects', 'HEAD').decode().splitlines()
    metadata = git('cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize)',
                   data=('\n'.join(line.split(' ', 1)[0] for line in objects) + '\n').encode())
    blobs = []
    for obj, meta in zip(objects, metadata.decode().splitlines()):
        oid, kind, size = meta.split()
        if kind == 'blob':
            blobs.append({'path': obj.split(' ', 1)[1], 'bytes': int(size), 'object': oid})
    historical_paths = sorted(set(git('log', '--format=', '--name-only', 'HEAD').decode().splitlines()) - {''})
    forbidden = ignored(historical_paths)
    assert not forbidden, ('Excluded files remain in reachable history', forbidden)
    tree = git('ls-tree', '-r', '-l', 'HEAD').decode().splitlines()
    report = {
        'status': 'passed',
        'head': git('rev-parse', 'HEAD').decode().strip(),
        'tracked_files': len(tracked),
        'tracked_bytes': sum(int(line.split('\t', 1)[0].split()[-1]) for line in tree),
        'reachable_unique_blob_bytes_uncompressed': sum(row['bytes'] for row in blobs),
        'largest_reachable_blobs': sorted(blobs, key=lambda row: row['bytes'], reverse=True)[:8],
        'frozen_inputs_and_scientific_source_match': True,
        'excluded_files_in_index_or_reachable_history': False,
        'scope': 'Repository contents and provenance; does not rerun GPU experiments.',
    }
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

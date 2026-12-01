#!/usr/bin/env python3
"""Download the public, pinned Qwen snapshot; verify bytes before local serving."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import shutil
import time
from urllib.request import Request, urlopen

PROJECT = Path(__file__).resolve().parents[1]
MODEL = 'Qwen/Qwen3-8B'
REVISION = 'b968826d9c46dd6066d109eabc6255188de91218'
DEST = PROJECT / 'models' / ('Qwen3-8B-' + REVISION)


def verify(path, row):
    sha = hashlib.sha256()
    blob = hashlib.sha1(('blob ' + str(row['size']) + '\0').encode())
    with path.open('rb') as stream:
        while data := stream.read(8 * 1024 * 1024):
            sha.update(data); blob.update(data)
    if path.stat().st_size != row['size']:
        raise ValueError('incorrect file size: ' + row['path'])
    expected, actual = (row['lfs']['oid'], sha.hexdigest()) if 'lfs' in row else (row['oid'], blob.hexdigest())
    if expected != actual:
        raise ValueError('upstream checksum mismatch: ' + row['path'])
    return {'file': row['path'], 'bytes': row['size'], 'sha256': sha.hexdigest(), 'upstream_verified': True}


def fetch(row):
    path = DEST / row['path']
    if path.exists():
        return verify(path, row)
    partial = path.with_suffix(path.suffix + '.partial')
    for attempt in range(3):
        offset = partial.stat().st_size if partial.exists() else 0
        if offset == row['size']:
            break
        try:
            req = Request(f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{row["path"]}', headers={'Range': f'bytes={offset}-'} if offset else {})
            with urlopen(req, timeout=120) as response:
                if offset and response.status != 206:
                    raise RuntimeError('server did not honor resume; preserved partial')
                with partial.open('ab') as stream:
                    shutil.copyfileobj(response, stream, 8 * 1024 * 1024)
            break
        except Exception as error:
            print(row['path'], 'attempt', attempt + 1, type(error).__name__, str(error), flush=True)
            if attempt == 2: raise
            time.sleep(2)
    result = verify(partial, row)
    partial.rename(path)
    print('verified', row['path'], row['size'], flush=True)
    return result


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    with urlopen(f'https://huggingface.co/api/models/{MODEL}/tree/{REVISION}?recursive=true&expand=false', timeout=30) as response:
        rows = [r for r in json.load(response) if r['type'] == 'file']
    needed = sum(r['size'] for r in rows if not (DEST / r['path']).exists())
    if shutil.disk_usage(DEST).free < needed + 8 * 1024**3:
        raise RuntimeError('insufficient space for model plus 8 GiB reserve')
    print('model', MODEL, 'revision', REVISION, 'required_bytes', needed, flush=True)
    (PROJECT / 'work/local_gpu_setup/upstream_tree.json').write_text(json.dumps(rows, indent=2) + '\n')
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        files = list(pool.map(fetch, rows))
    manifest = {'model': MODEL, 'model_revision': REVISION, 'tokenizer_revision': REVISION,
                'local_path': str(DEST), 'status': 'all_files_verified_against_upstream',
                'total_bytes': sum(r['bytes'] for r in files), 'files': files}
    (PROJECT / 'data/manifests/local_model.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    print('snapshot verified', manifest['total_bytes'], flush=True)

if __name__ == '__main__': main()

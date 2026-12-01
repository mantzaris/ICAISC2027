"""Explicit lossless panel stream layouts; no guessing or historical conversion."""
import json
from pathlib import Path
from .evidence import DurableRecords,recover
from .compressed_evidence import CompressedDurableRecords,recover_compressed
NAMES=('events','requests_log','trajectory','network_events','model_raw','model_lifecycle','telemetry')
FORMATS={'jsonl':('.jsonl',DurableRecords),'gzip_members_v1':('.jsonl.gz',CompressedDurableRecords)}
def layout(format_name):
    if format_name not in FORMATS:raise ValueError('unsupported evidence record format')
    suffix,_=FORMATS[format_name]
    return {'schema':1,'format':format_name,'streams':{name:name+suffix for name in NAMES}}
def stream_path(directory,name):
    directory=Path(directory)
    if name not in NAMES:raise ValueError('unknown panel stream')
    manifest=directory/'record_manifest.json'
    if not manifest.exists():return directory/(name+'.jsonl')
    value=json.loads(manifest.read_text())
    if value!=layout(value['format']):raise ValueError('invalid explicit panel stream layout')
    return directory/value['streams'][name]
def resolve_path(path):
    path=Path(path)
    # Without a manifest, historical paths remain literal. Only an explicit
    # per-stage layout can redirect a canonical logical stream name.
    if path.name.endswith('.jsonl') and path.name[:-6] in NAMES and (path.parent/'record_manifest.json').exists():
        return stream_path(path.parent,path.name[:-6])
    return path

def read_records(path):
    path=resolve_path(path)
    result=recover_compressed(path) if path.suffix=='.gz' else recover(path)
    if result['status']!='complete_records_only':raise ValueError('truncated evidence stream requires inspection: '+str(path))
    return result['records']

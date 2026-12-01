"""Read the verified original regression capture; never rewrite old evidence."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RECEIPT_SHA='f81cecb91f4a87599e62715a3d6e51f83d27a490c587d561c11fb3af22a95f2f'
def historical_root():
    p=ROOT/'data/manifests/integrated_cpu_regression_v1.json'
    if hashlib.sha256(p.read_bytes()).hexdigest()!=RECEIPT_SHA:raise ValueError('historical regression receipt changed')
    receipt=json.loads(p.read_text());out=(ROOT/receipt['immutable_input_directory']).resolve()
    if ROOT/'work' not in out.parents:raise ValueError('historical capture escapes project')
    return out

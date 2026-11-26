import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import torch

ROOT = Path(__file__).resolve().parents[1]

def device():
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is mandatory for scientific computation.")
    return torch.device("cuda")

def digest(value):
    if not isinstance(value, bytes):
        value=json.dumps(value, sort_keys=True, separators=(",",":"),allow_nan=False).encode()
    return hashlib.sha256(value).hexdigest()

def write_json(path, value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")
    os.replace(temp,path)

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def check_deadline(reserve_minutes=90):
    session=json.loads((ROOT/"runtime/session.json").read_text())
    deadline=dt.datetime.fromisoformat(session["deadline_utc"].replace("Z","+00:00"))
    remaining=(deadline-dt.datetime.now(dt.timezone.utc)).total_seconds()
    if remaining<reserve_minutes*60:
        raise RuntimeError(f"Execution deadline reserve reached: {remaining/60:.1f} minutes remain.")
    return remaining

def tensor(value, dtype=torch.float64):
    return torch.as_tensor(value,dtype=dtype,device=device())

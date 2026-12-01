"""Durable raw gzip-member records for measured storage-bounded long runs.

Each append is an independently CRC-checked gzip member containing one JSON line,
fsynced before it becomes visible in memory. Standard gzip readers concatenate
members. Existing raw files are not changed or deleted. A crash can leave only
a partial final member; recovery reports its bytes and never resumes implicitly.
"""
import copy
import gzip
import json
import os
from pathlib import Path
import threading
import zlib
from .evidence import DurableRecords,encode


class CompressedDurableRecords(DurableRecords):
    def __init__(self,path,records=()):
        list.__init__(self);self.path=Path(path);self.stream=self.path.open('xb');self.lock=threading.Lock();self.poisoned=False
        for record in records:self.append(record)
    def append(self,record):
        snapshot=copy.deepcopy(record)
        frame=gzip.compress(encode(snapshot).encode('utf-8'),compresslevel=6,mtime=0)
        with self.lock:
            if self.poisoned:raise RuntimeError('compressed evidence sink is poisoned after an uncertain append')
            try:self.stream.write(frame);self.stream.flush();os.fsync(self.stream.fileno())
            except BaseException:
                self.poisoned=True
                raise
            list.append(self,snapshot)
    def close(self):
        with self.lock:
            if not self.stream.closed:
                try:self.stream.flush();os.fsync(self.stream.fileno())
                finally:self.stream.close()


def recover_compressed(path):
    records=[];buffer=b'';inflater=None;pieces=[];read_bytes=0;member_start=0;last_complete=0
    with Path(path).open('rb') as stream:
        while True:
            if not buffer:
                buffer=stream.read(65536);read_bytes+=len(buffer)
                if not buffer:break
            if inflater is None:
                member_start=read_bytes-len(buffer);inflater=zlib.decompressobj(31);pieces=[]
            try:pieces.append(inflater.decompress(buffer))
            except zlib.error as error:
                raise ValueError(f'corrupt gzip member at byte {member_start}; retain file and inspect') from error
            if sum(map(len,pieces))>8*1024*1024:raise ValueError('evidence record exceeds8MiB recovery bound')
            buffer=inflater.unused_data
            if inflater.eof:
                raw=b''.join(pieces)
                if not raw.endswith(b'\n') or len(raw.splitlines())!=1:raise ValueError('member must contain exactly one JSON line')
                records.append(json.loads(raw));last_complete=read_bytes-len(buffer);inflater=None
    truncated=read_bytes-last_complete if inflater is not None else 0
    return {'records':records,'complete_members':len(records),'complete_bytes':last_complete,
            'truncated_tail_bytes':truncated,'status':'requires_inspection' if truncated else 'complete_records_only'}

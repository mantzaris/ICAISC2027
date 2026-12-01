"""Append-only local evidence with an fsync boundary for every record."""
from dataclasses import asdict, is_dataclass
import copy
import json
import os
from pathlib import Path
import threading


def encode(record):
    return json.dumps(record, sort_keys=True, allow_nan=False,
                      default=lambda value: asdict(value) if is_dataclass(value) else str(value)) + '\n'


class DurableRecords(list):
    """List-compatible evidence sink; persisted snapshots cannot alias live state.

    A killed process may leave a partial final JSON line, which recovery ignores
    and explicitly counts. Existing files are never overwritten or resumed here.
    """
    def __init__(self, path, records=()):
        super().__init__()
        self.path = Path(path)
        self.stream = self.path.open('x')
        self.lock = threading.Lock()
        for record in records: self.append(record)

    def append(self, record):
        snapshot = copy.deepcopy(record)
        line = encode(snapshot)
        with self.lock:
            self.stream.write(line)
            self.stream.flush()
            os.fsync(self.stream.fileno())
            super().append(snapshot)

    def close(self):
        with self.lock:
            if not self.stream.closed:
                self.stream.flush(); os.fsync(self.stream.fileno()); self.stream.close()


def recover(path):
    records, truncated_lines = [], 0
    with Path(path).open('rb') as stream:
        for line in stream:
            try: records.append(json.loads(line))
            except (json.JSONDecodeError, UnicodeDecodeError):
                truncated_lines += 1
    return {'records': records, 'invalid_lines': truncated_lines,
            'status': 'requires_inspection' if truncated_lines else 'complete_records_only'}

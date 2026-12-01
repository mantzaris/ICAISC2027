"""Conserved authorization reference ledger.

The ledger is a trusted single-writer service, not a consensus protocol. Remote
transport/host fencing and the idempotent host process registry are caller duties.
``launch`` records durable launch intent before returning admission. The host must
key its process registry by the returned agent ID, never spawn on every retry.
With no journal the same transitions are useful in simulation but not durable.
"""
from __future__ import annotations

from copy import deepcopy
import fcntl
import hashlib
import json
import os
from pathlib import Path
from threading import RLock


class LedgerError(ValueError):
    pass


class Ledger:
    def __init__(self, credits: int, host_capacity: int = 4, journal=None):
        if type(credits) is not int or credits < 1 or type(host_capacity) is not int or host_capacity < 1:
            raise LedgerError("positive integer capacities required")
        self.credits = credits
        self.host_capacity = host_capacity
        self._lock = RLock()
        self._file = None
        self._closed = False
        self._unavailable = False
        self._sequence = 0
        self._previous_hash = "0" * 64
        self._data = {"credits": [{"state": "F", "host": None, "operation": None} for _ in range(credits)],
                      "operations": {}, "transfers": {}}
        if journal is not None:
            path = Path(journal)
            path.parent.mkdir(parents=True, exist_ok=True)
            self._file = path.open("a+", encoding="utf-8")
            try:
                fcntl.flock(self._file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                if path.stat().st_size:
                    raise LedgerError("existing journal: use Ledger.recover")
                self._persist("initialize")
                directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
            except BaseException:
                self.close()
                raise

    def _persist(self, action):
        if self._file is None:
            return
        payload = {"sequence": self._sequence, "previous_hash": self._previous_hash,
                   "action": action, "credits": self.credits, "host_capacity": self.host_capacity,
                   "data": self._data, "ancestry": getattr(self, "_ancestry", None)}
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(canonical.encode()).hexdigest()
        self._file.write(json.dumps({"payload": payload, "sha256": digest}, sort_keys=True) + "\n")
        self._file.flush()
        os.fsync(self._file.fileno())
        self._sequence += 1
        self._previous_hash = digest

    @classmethod
    def recover(cls, journal):
        path = Path(journal)
        stream = path.open("a+", encoding="utf-8")
        try:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            stream.seek(0)
            previous, last, count = "0" * 64, None, 0
            for sequence, line in enumerate(stream):
                record = json.loads(line)  # Corruption/truncated tail fails closed.
                payload = record["payload"]
                canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
                digest = hashlib.sha256(canonical.encode()).hexdigest()
                if (digest != record["sha256"] or payload["sequence"] != sequence
                        or payload["previous_hash"] != previous):
                    raise LedgerError("journal integrity failure")
                previous, last, count = digest, payload, sequence + 1
            if last is None:
                raise LedgerError("empty journal")
            ledger = cls(last["credits"], last["host_capacity"])
            ledger._data, ledger._sequence, ledger._previous_hash = last["data"], count, previous
            ledger._ancestry = last.get("ancestry")
            ledger.assert_invariants()
            ledger._file = stream
            stream.seek(0, 2)
            return ledger
        except BaseException:
            stream.close()
            raise

    def close(self):
        self._closed = True
        if self._file is not None:
            self._file.close()
            self._file = None

    def _transaction(self, label, update):
        with self._lock:
            if self._closed or self._unavailable:
                raise LedgerError("closed or uncertain journal; recover before further admission")
            prior = deepcopy(self._data)
            try:
                result = update()
                self.assert_invariants()
                try:
                    self._persist(label)
                except BaseException:
                    self._unavailable = True  # A failed write may have partially reached storage.
                    raise
                return result
            except BaseException:
                self._data = prior
                raise

    def reserve(self, op_id: str, host_id: str, agent_id: str, parent_id=None) -> int:
        if not all(isinstance(x, str) and x for x in (op_id, host_id, agent_id)):
            raise LedgerError("nonempty string identifiers required")
        def update():
            prior = self._data["operations"].get(op_id)
            if prior is not None:
                if (prior["original_host"], prior["agent"], prior["parent"]) != (host_id, agent_id, parent_id):
                    raise LedgerError("conflicting duplicate reservation")
                return prior["credit"]
            if any(op["agent"] == agent_id for op in self._data["operations"].values()):
                raise LedgerError("agent ID already used (including retired agents)")
            if parent_id is not None and parent_id not in self.live_agents:
                raise LedgerError("parent is not live")
            if self.host_charged(host_id) >= self.host_capacity:
                raise LedgerError("host capacity exhausted")
            free = next((i for i, c in enumerate(self._data["credits"]) if c["state"] == "F"), None)
            if free is None:
                raise LedgerError("global credit supply exhausted")
            self._data["credits"][free] = {"state": "P", "host": host_id, "operation": op_id}
            self._data["operations"][op_id] = {"credit": free, "agent": agent_id,
                "original_host": host_id, "parent": parent_id, "launched": False, "retired": False}
            return free
        return self._transaction("reserve:" + op_id, update)

    def _operation(self, op_id):
        try:
            op = self._data["operations"][op_id]
        except KeyError as exc:
            raise LedgerError("unknown operation") from exc
        return op, self._data["credits"][op["credit"]]

    def launch(self, op_id: str) -> str:
        def update():
            op, credit = self._operation(op_id)
            if op["retired"] or credit["operation"] != op_id:
                raise LedgerError("retired/fenced operation cannot launch")
            if not op["launched"]:
                if credit["state"] != "P":
                    raise LedgerError("quarantined unlaunched operation requires reconciliation")
                op["launched"] = True
            return op["agent"]
        return self._transaction("launch_intent:" + op_id, update)

    def acknowledge(self, op_id: str):
        def update():
            op, credit = self._operation(op_id)
            if op["retired"]:
                return False  # Late ACK cannot reactivate a fenced generation.
            if not op["launched"]:
                raise LedgerError("acknowledgment before launch intent")
            credit["state"] = "A"
            return True
        return self._transaction("acknowledge:" + op_id, update)

    def quarantine(self, op_id: str):
        def update():
            op, credit = self._operation(op_id)
            if not op["retired"]:
                credit["state"] = "Q"
        return self._transaction("quarantine:" + op_id, update)

    def terminate(self, op_id: str, acknowledged: bool = False, fenced: bool = False):
        """Release only on trusted termination ACK or effective host fencing.

        A boolean is an attestation from the trusted host executor, never an LLM
        field. No timeout-only release exists; uncertain processes stay charged.
        """
        def update():
            op, credit = self._operation(op_id)
            if op["retired"]:
                return False
            if not (acknowledged or fenced):
                credit["state"] = "Q"
                return False
            op["retired"] = True
            credit.update(state="F", host=None, operation=None)
            return True
        return self._transaction("terminate:" + op_id, update)

    def transfer(self, op_id: str, target_host: str, transfer_id: str):
        """Atomically retarget an unlaunched reservation; repeated transfers dedupe.

        Transfer request delivery/host authorization is an external precondition.
        Live migration is deliberately unsupported.
        """
        if not all(isinstance(x, str) and x for x in (op_id, target_host, transfer_id)):
            raise LedgerError("nonempty string transfer identifiers required")
        def update():
            if transfer_id in self._data["transfers"]:
                if self._data["transfers"][transfer_id] != [op_id, target_host]:
                    raise LedgerError("conflicting duplicate transfer")
                return
            op, credit = self._operation(op_id)
            if op["retired"] or op["launched"] or credit["state"] != "P":
                raise LedgerError("only unlaunched pending reservation can transfer")
            if credit["host"] != target_host and self.host_charged(target_host) >= self.host_capacity:
                raise LedgerError("target host capacity exhausted")
            credit["host"] = target_host
            self._data["transfers"][transfer_id] = [op_id, target_host]
        return self._transaction("transfer:" + transfer_id, update)

    @property
    def live_agents(self):
        # Includes uncertain launch intents conservatively, even before OS spawn.
        return {op["agent"] for op in self._data["operations"].values()
                if op["launched"] and not op["retired"]}

    def host_charged(self, host_id):
        return sum(c["host"] == host_id and c["state"] != "F" for c in self._data["credits"])

    def counts(self):
        return {s: sum(c["state"] == s for c in self._data["credits"]) for s in "FPAQ"}

    def snapshot(self):
        return deepcopy(self._data)

    def export_state(self):
        """Domain state plus journal ancestry, excluding lock/file ownership."""
        with self._lock:
            if self._closed or self._unavailable:
                raise LedgerError("cannot snapshot a closed or uncertain ledger")
            return {"credits": self.credits, "host_capacity": self.host_capacity,
                    "data": deepcopy(self._data), "journal_sequence": self._sequence,
                    "journal_sha256": self._previous_hash,
                    "ancestry": deepcopy(getattr(self, "_ancestry", None))}

    @classmethod
    def branch_from(cls, state, journal=None, parent_snapshot_sha256=None):
        """Restore once into an independent journal; never reserve agents again."""
        ledger = cls(state['credits'], state['host_capacity'])
        ledger._data = deepcopy(state['data'])
        ledger.assert_invariants()
        ledger._ancestry = {"parent_snapshot_sha256": parent_snapshot_sha256,
                            "parent_journal_sequence": state['journal_sequence'],
                            "parent_journal_sha256": state['journal_sha256'],
                            "parent_ancestry": deepcopy(state.get('ancestry'))}
        if journal is not None:
            path = Path(journal)
            path.parent.mkdir(parents=True, exist_ok=True)
            ledger._file = path.open('a+', encoding='utf-8')
            try:
                fcntl.flock(ledger._file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                if path.stat().st_size:
                    raise LedgerError('branch journal must be new and empty')
                ledger._persist('branch_restore')
                directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
                try: os.fsync(directory)
                finally: os.close(directory)
            except BaseException:
                ledger.close()
                raise
        return ledger

    def assert_invariants(self):
        counts = self.counts()
        assert sum(counts.values()) == self.credits, "credit conservation"
        charged = self.credits - counts["F"]
        assert len(self.live_agents) <= charged <= self.credits, "live-credit bound"
        agent_ids = [op["agent"] for op in self._data["operations"].values()]
        assert len(agent_ids) == len(set(agent_ids)), "unique agent IDs"
        live_credits = []
        for op_id, op in self._data["operations"].items():
            if not op["retired"]:
                credit = self._data["credits"][op["credit"]]
                assert credit["operation"] == op_id and credit["state"] in "PAQ", "exclusive ownership"
                if op["launched"]:
                    live_credits.append(op["credit"])
        assert len(live_credits) == len(set(live_credits)), "injective live-credit assignment"
        for credit in self._data["credits"]:
            if credit["state"] == "F":
                assert credit["operation"] is None and credit["host"] is None
            else:
                assert credit["operation"] in self._data["operations"]
                assert self.host_charged(credit["host"]) <= self.host_capacity, "host capacity"

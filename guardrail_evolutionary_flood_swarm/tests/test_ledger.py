import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from gprme.ledger import Ledger, LedgerError


class LedgerTests(unittest.TestCase):
    def test_reservation_before_launch_and_budget(self):
        ledger = Ledger(1)
        with self.assertRaises(LedgerError):
            ledger.launch("unknown")
        ledger.reserve("birth", "h0", "a0")
        self.assertEqual(ledger.counts(), {"F": 0, "P": 1, "A": 0, "Q": 0})
        self.assertEqual(ledger.launch("birth"), "a0")
        self.assertEqual(ledger.live_agents, {"a0"})
        with self.assertRaises(LedgerError):
            ledger.reserve("second", "h1", "a1")

    def test_duplicate_launch_and_reservation_are_idempotent(self):
        ledger = Ledger(2)
        ledger.reserve("birth", "h0", "a0")
        for _ in range(3):
            self.assertEqual(ledger.reserve("birth", "h0", "a0"), 0)
            self.assertEqual(ledger.launch("birth"), "a0")
        self.assertEqual(len(ledger.live_agents), 1)
        with self.assertRaises(LedgerError):
            ledger.reserve("birth", "h1", "other")

    def test_timeout_never_refunds_potentially_live_process(self):
        ledger = Ledger(1)
        ledger.reserve("birth", "h0", "a0")
        ledger.launch("birth")
        self.assertFalse(ledger.terminate("birth"))
        self.assertEqual(ledger.counts()["Q"], 1)
        self.assertEqual(ledger.live_agents, {"a0"})
        with self.assertRaises(LedgerError):
            ledger.reserve("other", "h1", "a1")

    def test_late_ack_settles_quarantine(self):
        ledger = Ledger(1)
        ledger.reserve("birth", "h0", "a0")
        ledger.launch("birth")
        ledger.quarantine("birth")
        self.assertTrue(ledger.acknowledge("birth"))
        self.assertEqual(ledger.counts()["A"], 1)

    def test_fencing_blocks_stale_launch_and_ack(self):
        ledger = Ledger(1)
        ledger.reserve("birth", "h0", "a0")
        ledger.launch("birth")
        ledger.terminate("birth", fenced=True)
        ledger.reserve("new", "h0", "a1")
        self.assertFalse(ledger.acknowledge("birth"))
        with self.assertRaises(LedgerError):
            ledger.launch("birth")
        with self.assertRaises(LedgerError):
            ledger.reserve("reuse", "h0", "a0")
        ledger.assert_invariants()

    def test_parent_retirement_preserves_live_descendant_credit(self):
        ledger = Ledger(2)
        ledger.reserve("p", "h0", "parent")
        ledger.launch("p")
        ledger.reserve("c", "h1", "child", parent_id="parent")
        ledger.launch("c")
        ledger.terminate("p", acknowledged=True)
        self.assertEqual(ledger.live_agents, {"child"})
        self.assertEqual(ledger.counts()["P"], 1)
        with self.assertRaises(LedgerError):
            ledger.reserve("orphan", "h0", "other", parent_id="parent")

    def test_host_capacity_and_transfer_deduplication(self):
        ledger = Ledger(3, host_capacity=1)
        ledger.reserve("a", "h0", "agent0")
        with self.assertRaises(LedgerError):
            ledger.reserve("b", "h0", "agent1")
        ledger.transfer("a", "h1", "xfer")
        ledger.transfer("a", "h1", "xfer")
        self.assertEqual(ledger.host_charged("h1"), 1)
        ledger.reserve("b", "h0", "agent1")
        with self.assertRaises(LedgerError):
            ledger.transfer("b", "h1", "xfer2")
        ledger.launch("a")
        with self.assertRaises(LedgerError):
            ledger.transfer("a", "h0", "xfer3")
        with self.assertRaises(LedgerError):
            ledger.transfer("b", "h1", "xfer")

    def test_restart_between_reservation_and_launch(self):
        with tempfile.TemporaryDirectory() as temporary:
            journal = Path(temporary) / "ledger.jsonl"
            ledger = Ledger(2, journal=journal)
            ledger.reserve("a", "h0", "agent")
            ledger.close()
            recovered = Ledger.recover(journal)
            self.assertEqual(recovered.counts()["P"], 1)
            self.assertEqual(recovered.launch("a"), "agent")
            recovered.close()
            recovered = Ledger.recover(journal)
            self.assertEqual(recovered.launch("a"), "agent")
            self.assertEqual(recovered.live_agents, {"agent"})
            recovered.close()

    def test_journal_is_durable_before_admission_returns(self):
        with tempfile.TemporaryDirectory() as temporary:
            journal = Path(temporary) / "ledger.jsonl"
            ledger = Ledger(1, journal=journal)
            ledger.reserve("a", "h0", "agent")
            ledger.launch("a")
            record = json.loads(journal.read_text().splitlines()[-1])
            self.assertTrue(record["payload"]["data"]["operations"]["a"]["launched"])
            self.assertEqual(record["payload"]["action"], "launch_intent:a")
            ledger.close()

    def test_second_writer_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            journal = Path(temporary) / "ledger.jsonl"
            ledger = Ledger(1, journal=journal)
            with self.assertRaises(BlockingIOError):
                Ledger.recover(journal)
            ledger.close()

    def test_corrupted_journal_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            journal = Path(temporary) / "ledger.jsonl"
            ledger = Ledger(1, journal=journal)
            ledger.reserve("a", "h0", "agent")
            ledger.close()
            original = journal.read_text()
            journal.write_text(original.replace('"agent"', '"forged"'))
            with self.assertRaises(LedgerError):
                Ledger.recover(journal)
            journal.write_text(original + '{"partial":')
            with self.assertRaises(ValueError):
                Ledger.recover(journal)

    def test_failed_write_prevents_admission(self):
        ledger = Ledger(1)
        ledger.reserve("a", "h0", "agent")
        with patch.object(ledger, "_persist", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                ledger.launch("a")
        self.assertEqual(ledger.live_agents, set())
        self.assertEqual(ledger.counts()["P"], 1)
        with self.assertRaises(LedgerError):
            ledger.launch("a")  # Cannot proceed after an ambiguous storage write.

    def test_no_early_ack_or_unreconciled_launch(self):
        ledger = Ledger(1)
        ledger.reserve("a", "h0", "agent")
        with self.assertRaises(LedgerError):
            ledger.acknowledge("a")
        ledger.quarantine("a")
        with self.assertRaises(LedgerError):
            ledger.launch("a")


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from agentbridge import Ledger
from bridge_checkpoint import create_checkpoint
from bridge_exchange import Exchange
from test_bridge_checkpoint import example


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "test.db"
        self.db = Exchange(self.path)
        self.spec = example()
        self.raw = create_checkpoint(self.spec)
        self.rev = self.spec["revision"]
        self.db.claim_lease(self.spec["task"], self.spec["source"])

    def test_atomic_transfer(self):
        receipt = self.db.deliver(self.raw, 1, expected_revision=self.rev)
        self.assertEqual(receipt["generation"], 2)
        self.assertFalse(receipt["replayed"])
        self.assertFalse(self.db.finish_lease("issue-1", "claude", 1))
        self.assertEqual(self.db.inbox("claude"), [])
        self.assertEqual(self.db.inbox("codex")[0]["id"], receipt["id"])
        self.assertEqual(self.db.receive("codex", receipt["id"], expected_revision=self.rev), self.raw)
        self.assertIsNone(self.db.receive("claude", receipt["id"], expected_revision=self.rev))
        self.assertTrue(self.db.finish_lease("issue-1", "codex", 2))
        self.assertEqual(self.db.inbox("codex"), [])
        self.assertIsNone(self.db.receive("codex", receipt["id"], expected_revision=self.rev))

    def test_concurrent_retry(self):
        def deliver(_):
            return Exchange(self.path).deliver(self.raw, 1, expected_revision=self.rev)
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(deliver, range(12)))
        self.assertEqual(len({r["id"] for r in results}), 1)
        self.assertEqual(sum(not r["replayed"] for r in results), 1)
        self.assertEqual(len(self.db.events("issue-1")), 2)

    def test_competing_checkpoints(self):
        variants = [create_checkpoint({**self.spec, "summary": "Variant "+str(n)}) for n in range(8)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda raw: Exchange(self.path).deliver(
                raw, 1, expected_revision=self.rev), variants))
        self.assertEqual(sum(r is not None for r in results), 1)
        self.assertEqual(len(self.db.inbox("codex")), 1)

    def test_revision_mismatch_no_transfer(self):
        with self.assertRaises(ValueError):
            self.db.deliver(self.raw, 1, expected_revision="2"*40)
        with self.assertRaises(ValueError):
            self.db.deliver(self.raw, 1, expected_revision=None)
        self.assertEqual(self.db.leases()[0]["owner"], "claude")

    def test_expired_rejected(self):
        with patch.object(self.db, "_now", return_value=2**62):
            self.assertIsNone(self.db.deliver(self.raw, 1, expected_revision=self.rev))

    def test_replay_after_finish_is_not_new_lease(self):
        receipt = self.db.deliver(self.raw, 1, expected_revision=self.rev)
        self.db.finish_lease("issue-1", "codex", 2)
        replay = self.db.deliver(self.raw, 1, expected_revision=self.rev)
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["expires_at"], receipt["expires_at"])
        self.assertEqual(self.db.leases(), [])

    def test_renewal_and_transfer_hide_stale_inbox(self):
        receipt = self.db.deliver(self.raw, 1, expected_revision=self.rev)
        renewed = self.db.renew_lease("issue-1", "codex", 2, ttl=3000)
        self.assertEqual(self.db.inbox("codex")[0]["expires_at"], renewed["expires_at"])
        self.db.transfer_lease("issue-1", "codex", 2, "local")
        self.assertIsNone(self.db.receive("codex", receipt["id"], expected_revision=self.rev))
        self.assertEqual(self.db.inbox("codex"), [])

    def test_persisted_after_reopen(self):
        receipt = self.db.deliver(self.raw, 1, expected_revision=self.rev)
        self.assertEqual(Exchange(self.path).receive("codex", receipt["id"], expected_revision=self.rev), self.raw)

    def test_wrong_owner_and_generation(self):
        self.assertIsNone(self.db.deliver(self.raw, 2, expected_revision=self.rev))
        raw = create_checkpoint({**self.spec, "source":"other"})
        self.assertIsNone(self.db.deliver(raw, 1, expected_revision=self.rev))

    def test_transaction_rollback_on_event_failure(self):
        with patch.object(self.db, "_event", side_effect=RuntimeError("fixture")):
            with self.assertRaises(RuntimeError):
                self.db.deliver(self.raw, 1, expected_revision=self.rev)
        self.assertEqual(Ledger(self.path).leases()[0]["owner"], "claude")
        self.assertEqual(self.db.inbox("codex"), [])

    def test_receive_wrong_revision(self):
        receipt = self.db.deliver(self.raw, 1, expected_revision=self.rev)
        with self.assertRaises(ValueError):
            self.db.receive("codex", receipt["id"], expected_revision="2"*40)

    def test_cli_roundtrip(self):
        import subprocess
        import sys
        import json
        prefix = [sys.executable, "-m", "bridge_exchange", "--db", str(self.path)]
        sent = subprocess.run(prefix+["deliver","1","--expect-revision",self.rev],
                              input=self.raw,capture_output=True,check=True)
        receipt = json.loads(sent.stdout)
        received = subprocess.run(prefix+["receive","codex",receipt["id"],
                                           "--expect-revision",self.rev],
                                  capture_output=True,check=True)
        self.assertEqual(received.stdout,self.raw)

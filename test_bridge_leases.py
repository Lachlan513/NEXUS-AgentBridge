"""Recovery and fencing regression tests with isolated local databases."""
import io
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from agentbridge import Ledger
from bridge_cli import main


class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "ledger.db"
        self.db = Ledger(self.path)

    def test_atomic_concurrent_claims(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            rows = list(pool.map(lambda n: Ledger(self.path).claim_lease("work", f"w{n}"), range(24)))
        self.assertEqual(sum(row is not None for row in rows), 1)
        self.assertEqual(self.db.leases()[0]["generation"], 1)

    def test_expiry_reclaim_and_same_owner_fencing(self):
        with patch.object(self.db, "_now", return_value=1000):
            first = self.db.claim_lease("work", "claude", ttl=10)
            self.assertIsNone(self.db.claim_lease("work", "codex"))
            self.assertIsNone(self.db.renew_lease("work", "codex", 1))
        with patch.object(self.db, "_now", return_value=1010):
            self.assertTrue(self.db.leases()[0]["expired"])
            self.assertEqual(self.db.status()["expired_leases"], 1)
            self.assertFalse(self.db.finish_lease("work", "claude", first["generation"]))
            self.assertIsNone(self.db.renew_lease("work", "claude", 1))
            second = self.db.claim_lease("work", "claude")
            self.assertEqual(second["generation"], 2)
            self.assertFalse(self.db.finish_lease("work", "claude", first["generation"]))
            self.assertTrue(self.db.finish_lease("work", "claude", second["generation"], "done"))
            self.assertIsNone(self.db.claim_lease("work", "codex"))
        self.assertEqual([e[1] for e in self.db.events("work")],
                         ["lease-claim", "lease-reclaim", "lease-finish"])

    def test_legacy_operations_cannot_mutate_lease(self):
        self.db.claim_lease("work", "a")
        self.assertFalse(self.db.finish("work", "a"))
        self.assertFalse(self.db.release("work", "a"))
        self.assertFalse(self.db.transfer("work", "a", "b"))
        with patch.object(self.db, "_now", return_value=2**62):
            self.assertFalse(self.db.finish("work", "a"))
            self.assertFalse(self.db.release("work", "a"))
            self.assertFalse(self.db.transfer("work", "a", "b"))
        self.assertTrue(self.db.claim("manual", "a"))
        self.assertIsNone(self.db.claim_lease("manual", "b"))
        self.assertTrue(self.db.release("manual", "a"))
        self.assertEqual(self.db.claim_lease("manual", "b")["generation"], 1)

    def test_transfer_renew_and_release(self):
        with patch.object(self.db, "_now", return_value=100):
            first = self.db.claim_lease("work", "a", 5)
        with patch.object(self.db, "_now", return_value=104):
            renewed = self.db.renew_lease("work", "a", first["generation"], ttl=10)
            self.assertEqual(renewed["expires_at"], 114)
            moved = self.db.transfer_lease("work", "a", 1, "b", ttl=20, note="handoff")
            self.assertEqual(moved["generation"], 2)
            self.assertFalse(self.db.release_lease("work", "a", 1))
            self.assertFalse(self.db.finish_lease("work", "b", 1))
            self.assertTrue(self.db.release_lease("work", "b", 2, "interrupted"))
            self.assertEqual(self.db.status(), {"queued": 1, "active": 0, "done": 0,
                                                "leased": 0, "expired_leases": 0})
            self.assertEqual(self.db.claim_lease("work", "c")["generation"], 3)
            self.assertEqual(self.db.tasks()[0][3], "interrupted")

    def test_manual_legacy_database_migration(self):
        path = Path(self.temp.name) / "legacy.db"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE tasks(id TEXT PRIMARY KEY, owner TEXT NOT NULL, status TEXT NOT NULL, note TEXT NOT NULL DEFAULT '')")
            db.execute("INSERT INTO tasks VALUES ('old','a','active','legacy')")
        migrated = Ledger(path)
        self.assertIsNone(migrated.claim_lease("old", "b"))
        self.assertTrue(migrated.release("old", "a"))
        self.assertEqual(migrated.claim_lease("old", "b")["generation"], 1)

    def test_ttl_generation_validation(self):
        for ttl in (0, -1, 86401, True, 0.5):
            with self.assertRaises(ValueError):
                self.db.claim_lease("work", "a", ttl)
        for generation in (0, -1, True, "1", 2**63):
            with self.assertRaises(ValueError):
                self.db.finish_lease("work", "a", generation)

    def test_cli_error_and_status(self):
        args = ["--db", str(self.path)]
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(main(args + ["lease-claim", "work", "a", "--ttl", "0"]), 2)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(args + ["lease-claim", "work", "a"]), 0)
        self.assertEqual(json.loads(out.getvalue())["generation"], 1)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(args + ["lease-finish", "work", "a", "999"]), 1)
            self.assertEqual(main(args + ["lease-finish", "work", "a", "1"]), 0)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(args + ["status"]), 0)
        self.assertEqual(json.loads(out.getvalue())["done"], 1)

    def test_concurrent_cli_processes(self):
        cmd = [sys.executable, "-m", "bridge_cli", "--db", str(self.path), "lease-claim", "process-task"]
        with ThreadPoolExecutor(max_workers=4) as pool:
            completed = list(pool.map(lambda n: subprocess.run(
                [*cmd, f"process-{n}"], capture_output=True, text=True, timeout=20), range(8)))
        self.assertEqual(sorted(p.returncode for p in completed), [0] + [1]*7)
        self.assertEqual(len(self.db.leases()), 1)


if __name__ == "__main__":
    unittest.main()

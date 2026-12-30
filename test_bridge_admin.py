import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from agentbridge import Ledger
from bridge_admin import backup, doctor, import_usage


class AdminTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "state.db"
        self.db = Ledger(self.path)
        self.row = {"id":"synthetic-001","agent":"codex","source":"fixture",
                    "input_tokens":20,"output_tokens":10}

    def send(self, *rows):
        return import_usage(self.path, json.dumps(rows).encode())

    def test_idempotent_import(self):
        self.assertEqual(self.send(self.row)["inserted"], 1)
        self.assertEqual(self.send(self.row)["duplicates"], 1)
        self.assertEqual(self.db.usage_summary(), [("codex","fixture",1,20,10)])

    def test_conflict_rolls_back(self):
        self.send(self.row)
        with self.assertRaises(ValueError):
            self.send({**self.row,"id":"new"}, {**self.row,"input_tokens":21})
        self.assertEqual(self.db.usage_summary(), [("codex","fixture",1,20,10)])

    def test_concurrent_retry(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _:self.send(self.row), range(8)))
        self.assertEqual(sum(r["inserted"] for r in results), 1)

    def test_no_invalid_counts(self):
        for value in (-1, 1.5, True, 2**53):
            with self.assertRaises(ValueError):
                self.send({**self.row,"output_tokens":value})
        self.assertEqual(self.db.usage_summary(), [])

    def test_duplicate_json_key_rejected(self):
        with self.assertRaises(ValueError):
            import_usage(self.path,b'[{"id":"a","id":"b"}]')

    def test_online_backup_does_not_overwrite(self):
        self.db.claim_lease("job","owner")
        target = self.path.with_name("backup.db")
        self.assertTrue(backup(self.path,target)["verified"])
        self.assertEqual(Ledger(target).tasks(), self.db.tasks())
        with self.assertRaises(FileExistsError):
            backup(self.path,target)
        self.assertEqual(Ledger(target).tasks(), self.db.tasks())

    def test_invalid_database_no_partial_backup(self):
        source = self.path.with_name("invalid.db")
        source.write_text("not sqlite")
        target = self.path.with_name("backup.db")
        with self.assertRaises(sqlite3.Error):
            backup(source,target)
        self.assertFalse(target.exists())

    @patch("bridge_admin.shutil.which", return_value=None)
    def test_doctor_offline(self, which):
        result = doctor()
        self.assertFalse(result["network_used"])
        self.assertFalse(result["provider_compatibility_verified"])
        self.assertEqual(result["providers"], {"claude":False,"codex":False})

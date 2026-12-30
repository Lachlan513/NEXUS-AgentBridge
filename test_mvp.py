import io
import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

from agentbridge import Ledger
from bridge_cli import main
from bridge_runner import run_agent


class MVPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.db"
        self.ledger = Ledger(self.path)

    def test_atomic_claim(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda i: self.ledger.claim("shared", str(i)), range(16)))
        self.assertEqual(sum(results), 1)
        self.assertEqual(len(self.ledger.events("shared")), 1)

    def test_transfer_and_finish(self):
        self.assertTrue(self.ledger.claim("task", "claude"))
        self.assertFalse(self.ledger.transfer("task", "other", "codex"))
        self.assertTrue(self.ledger.transfer("task", "claude", "codex", "tests pending"))
        self.assertFalse(self.ledger.finish("task", "claude"))
        self.assertTrue(self.ledger.finish("task", "codex"))
        self.assertEqual([r[1] for r in self.ledger.events("task")], ["claim", "transfer", "finish"])

    def test_release_and_recovery(self):
        self.ledger.claim("task", "a")
        self.assertFalse(self.ledger.release("task", "b"))
        self.assertTrue(self.ledger.release("task", "a", "resume from tests"))
        self.assertTrue(self.ledger.claim("task", "b"))
        self.assertEqual(self.ledger.tasks(), [("task", "b", "active", "resume from tests")])

    def test_memory_persistence(self):
        self.ledger.remember("one", "key", "value")
        self.ledger.remember("two", "key", "other")
        self.ledger.remember("one", "key", "new")
        db = Ledger(self.path)
        self.assertEqual(db.recall("one", "key"), "new")
        self.assertTrue(db.forget("one", "key"))
        self.assertIsNone(db.recall("one", "key"))
        self.assertEqual(db.recall("two", "key"), "other")

    def test_usage_by_source(self):
        self.ledger.record_usage("claude", 100, 20, "manual")
        self.ledger.record_usage("claude", 25, 5, "manual")
        self.ledger.record_usage("claude", 10, 2, "example")
        self.assertEqual(self.ledger.usage_summary(),
                         [("claude", "example", 1, 10, 2), ("claude", "manual", 2, 125, 25)])
        for invalid in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                self.ledger.record_usage("claude", invalid, 0, "manual")

    def test_legacy_db(self):
        path = Path(self.temp.name) / "legacy.db"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE tasks(id TEXT PRIMARY KEY, owner TEXT NOT NULL, status TEXT NOT NULL, note TEXT NOT NULL DEFAULT '')")
            db.execute("INSERT INTO tasks VALUES ('old','a','active','')")
        upgraded = Ledger(path)
        self.assertEqual(upgraded.tasks(), [("old", "a", "active", "")])
        self.assertTrue(upgraded.release("old", "a"))

    def test_cli_workflow(self):
        args = ["--db", str(self.path)]
        self.assertEqual(main(args + ["claim", "task", "claude"]), 0)
        self.assertEqual(main(args + ["claim", "task", "codex"]), 1)
        self.assertEqual(main(args + ["transfer", "task", "claude", "codex"]), 0)
        self.assertEqual(main(args + ["finish", "task", "codex"]), 0)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(args + ["list"]), 0)
        self.assertEqual(json.loads(out.getvalue()), [["task", "codex", "done", ""]])

    def test_cli_handoff_and_dry_run(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["handoff", "task", "claude", "codex", "--context", "x", "--context", "x"])
        self.assertEqual(json.loads(out.getvalue())["context"], ["x"])
        out = io.StringIO()
        with patch("sys.stdin", io.StringIO("test prompt")), redirect_stdout(out):
            main(["run", "codex"])
        self.assertFalse(json.loads(out.getvalue())["executed"])

    @patch("bridge_runner.shutil.which", return_value="/fake/codex")
    @patch("bridge_runner.subprocess.run")
    def test_explicit_workdir_and_stdin(self, run, which):
        with self.assertRaises(ValueError):
            run_agent("codex", "prompt", execute=True)
        run.assert_not_called()
        run.return_value = SimpleNamespace(returncode=0, stdout="ok", stderr="")
        result = run_agent("codex", "--untrusted", execute=True, workdir=self.temp.name)
        self.assertEqual(result["stdout"], "ok")
        self.assertEqual(run.call_args.args[0], ["/fake/codex", "exec", "-"])
        self.assertEqual(run.call_args.kwargs["input"], "--untrusted")
        self.assertEqual(run.call_args.kwargs["cwd"], Path(self.temp.name).resolve())

    def test_invalid_timeout(self):
        for timeout in (0, -1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                run_agent("claude", "prompt", timeout=timeout)

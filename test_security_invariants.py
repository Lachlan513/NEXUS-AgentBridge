"""Offline regression checks for security-relevant boundaries, not a security audit."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from bridge_checkpoint import MAX_BYTES, verify_checkpoint
from bridge_admin import backup, import_usage
from bridge_runner import run_agent
from agentbridge import Ledger


class SecurityInvariants(unittest.TestCase):
    @patch("bridge_runner.subprocess.run")
    def test_preview_does_not_dispatch(self, run):
        for target in ("claude", "codex"):
            self.assertFalse(run_agent(target, "fictional; echo do not execute")["executed"])
        run.assert_not_called()

    def test_import_and_checkpoint_hard_limits(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"state.db"
            with self.assertRaises(ValueError):
                import_usage(path,b"x"*(MAX_BYTES+1))
            self.assertFalse(path.exists())
            with self.assertRaises(ValueError):
                verify_checkpoint(b"x"*(MAX_BYTES+1),MAX_BYTES)

    @unittest.skipIf(os.name == "nt","POSIX permission test")
    def test_backup_private_mode(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"state.db"
            Ledger(path)
            dest = path.with_name("backup.db")
            backup(path,dest)
            self.assertEqual(dest.stat().st_mode & 0o077,0)

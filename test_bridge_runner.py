import unittest
from unittest.mock import patch
from bridge_runner import run_agent

class RunnerTests(unittest.TestCase):
    @patch("bridge_runner.subprocess.run")
    def test_dry_run(self, run):
        self.assertFalse(run_agent("claude", "test")["executed"])
        run.assert_not_called()

    def test_unknown(self):
        with self.assertRaises(ValueError):
            run_agent("unknown", "test")

    @patch("bridge_runner.shutil.which", return_value=None)
    def test_missing_binary(self, which):
        with self.assertRaises(FileNotFoundError):
            run_agent("codex", "test", execute=True)

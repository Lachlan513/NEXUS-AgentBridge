import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from bridge_checkpoint import create_checkpoint, evaluate_checkpoint
from test_bridge_checkpoint import example


class ReviewGateTests(unittest.TestCase):
    def packet(self, result="pass"):
        spec = example()
        spec["checks"][0]["result"] = result
        return create_checkpoint(spec)

    def test_ready_only_for_review(self):
        result = evaluate_checkpoint(self.packet(), ["unit"], expected_revision="1"*40)
        self.assertTrue(result["ready_for_review"])
        self.assertFalse(result["authorized_to_deploy"])
        self.assertEqual(result["evidence"], "caller-reported")

    def test_missing_failed_and_stale(self):
        result = evaluate_checkpoint(self.packet("fail"), ["unit", "lint"], expected_revision="2"*40)
        self.assertFalse(result["ready_for_review"])
        self.assertEqual({r["code"] for r in result["reasons"]},
                         {"checkpoint-revision-mismatch", "required-check-not-passed", "missing-check"})

    def test_optional_failure_blocks(self):
        spec = example()
        spec["checks"][0]["result"] = "pass"
        spec["checks"].append({"name": "security", "result": "fail", "evidence": "Failure"})
        result = evaluate_checkpoint(create_checkpoint(spec), ["unit"], expected_revision="1"*40)
        self.assertEqual(result["reasons"], [{"code": "reported-failure", "check": "security"}])

    def test_skip_and_unknown_do_not_pass(self):
        for state in ("skip", "unknown"):
            self.assertFalse(evaluate_checkpoint(self.packet(state), ["unit"],
                                                  expected_revision="1"*40)["ready_for_review"])

    @patch("bridge_checkpoint.git_snapshot", return_value={"revision": "1"*40, "dirty": True})
    def test_dirty_local_snapshot(self, snapshot):
        result = evaluate_checkpoint(self.packet(), ["unit"], workdir="fixture")
        self.assertEqual(result["reasons"], [{"code": "dirty-worktree"}])
        snapshot.assert_called_once_with("fixture")

    def test_expected_revision_required(self):
        with self.assertRaises(ValueError):
            evaluate_checkpoint(self.packet(), ["unit"])
        with self.assertRaises(ValueError):
            evaluate_checkpoint(self.packet(), [], expected_revision="1"*40)

    def test_cli_distinguishes_blocked_from_invalid(self):
        cmd = [sys.executable, "-m", "bridge_checkpoint", "evaluate", "--require-check", "unit",
               "--expect-revision", "1"*40]
        completed = subprocess.run(cmd, input=self.packet("unknown"), capture_output=True)
        self.assertEqual(completed.returncode, 3)
        self.assertFalse(json.loads(completed.stdout)["ready_for_review"])
        completed = subprocess.run(cmd, input=b"invalid", capture_output=True)
        self.assertEqual(completed.returncode, 1)
        completed = subprocess.run(cmd, input=self.packet(), capture_output=True)
        self.assertEqual(completed.returncode, 0)

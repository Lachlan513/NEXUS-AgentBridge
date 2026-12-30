"""Reproduce a real local Git/test/checkpoint review, without an AI provider.

A temporary toy repository is created; no existing repository or user files
are modified. Reviewers are process labels, not independent people or models.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from bridge_checkpoint import create_checkpoint, evaluate_checkpoint, git_snapshot
from bridge_exchange import Exchange


def demo(object_format="sha1"):
    if object_format not in ("sha1", "sha256"):
        raise ValueError("Unsupported Git object format")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        repo = root / "fixture"
        repo.mkdir()

        def git(*args):
            return subprocess.run(["git", "-C", str(repo), *args],
                                  capture_output=True, check=True, timeout=20)

        git("init", "--object-format=" + object_format)
        (repo / "calculator.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
        (repo / "test_calculator.py").write_text(
            "import unittest\nfrom calculator import add\n"
            "class AddTest(unittest.TestCase):\n"
            "    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n",
            encoding="utf-8")
        git("add", "calculator.py", "test_calculator.py")
        git("-c", "user.name=AgentBridge Demo", "-c", "user.email=demo@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-m", "Create local fixture")
        snapshot = git_snapshot(repo)
        assert not snapshot["dirty"]
        revision = snapshot["revision"]
        bridge = Exchange(root / "ledger.db")
        lease = bridge.claim_lease("fixture-review", "author")
        # Run real checks on the local fixture, not on a user's source or a model.
        supplied = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-v"],
                                  cwd=repo, capture_output=True, timeout=20)
        assert supplied.returncode == 0
        packet = create_checkpoint({
            "task": "fixture-review", "source": "author", "target": "reviewer",
            "revision": revision, "summary": "Review the small calculator fixture",
            "checks": [{"name": "unit", "result": "pass",
                        "evidence": "Local unittest process exited zero; rerun to verify"}],
            "context": ["Review the fixture and rerun the test."],
        })
        receipt = bridge.deliver(packet, lease["generation"], expected_revision=revision)
        assert receipt is not None
        retrieved = bridge.receive("reviewer", receipt["id"], expected_revision=revision)
        assert retrieved == packet
        reviewer_test = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-v"],
                                       cwd=repo, capture_output=True, timeout=20)
        assert reviewer_test.returncode == 0
        review = evaluate_checkpoint(retrieved, ["unit"], workdir=repo)
        assert review["ready_for_review"] and not review["authorized_to_deploy"]
        stale_rejected = not bridge.finish_lease("fixture-review", "author", lease["generation"])
        assert stale_rejected
        (repo / "untracked.txt").write_text("dirty fixture", encoding="utf-8")
        dirty_blocked = not evaluate_checkpoint(retrieved, ["unit"], workdir=repo)["ready_for_review"]
        assert dirty_blocked
        (repo / "untracked.txt").unlink()
        assert bridge.finish_lease("fixture-review", "reviewer", receipt["generation"])
        return {"fixture": True, "git_format": object_format, "revision": revision,
                "real_local_test_processes": 2, "stale_owner_rejected": stale_rejected,
                "dirty_worktree_blocked": dirty_blocked, "completed_tasks": bridge.status()["done"],
                "provider_calls": 0, "authorized_to_deploy": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--object-format", choices=("sha1", "sha256"), default="sha1")
    print(json.dumps(demo(parser.parse_args().object_format), indent=2))

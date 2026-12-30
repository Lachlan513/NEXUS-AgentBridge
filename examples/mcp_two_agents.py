"""Two real AgentBridge MCP server processes hand real Git work to each other.

Each server is a separate process with its own worker label and Git worktree, exactly
as two coding agents would start them. This script plays the part of both agents, so no
model, network or account is involved. Requires only Python 3.10+, Git and the package.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


class Agent:
    """Minimal MCP stdio client for one worker."""

    def __init__(self, name, db, repo):
        self.next_id = 0
        self.process = subprocess.Popen(
            [sys.executable, "-m", "bridge_mcp", "--db", str(db), "--agent", name, "--repo", str(repo)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "example", "version": "1"}})
        self.send({"method": "notifications/initialized"})

    def send(self, message):
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", **message}).encode() + b"\n")
        self.process.stdin.flush()

    def request(self, method, params):
        self.next_id += 1
        self.send({"id": self.next_id, "method": method, "params": params})
        response = json.loads(self.process.stdout.readline())
        assert response["id"] == self.next_id and "error" not in response, response
        return response["result"]

    def call(self, tool, **arguments):
        result = self.request("tools/call", {"name": tool, "arguments": arguments})
        return not result["isError"], result["structuredContent"]

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=10)
        self.process.stdout.close()


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=Example",
                           "-c", "user.email=example@example.invalid", "-c", "commit.gpgsign=false", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


def demo():
    steps = []
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        writer_tree, reviewer_tree, db = root / "writer", root / "reviewer", root / "ledger.db"
        writer_tree.mkdir()
        git(writer_tree, "init", "-q")
        (writer_tree / "add.py").write_text("def add(a, b):\n    return a - b\n")
        git(writer_tree, "add", ".")
        git(writer_tree, "commit", "-qm", "Add with a bug")
        git(writer_tree, "worktree", "add", "-q", "--detach", str(reviewer_tree))

        writer = Agent("claude", db, writer_tree)
        reviewer = Agent("codex", db, reviewer_tree)
        try:
            def step(name, expected, outcome):
                ok, value = outcome
                assert ok is expected, (name, value)
                steps.append({"step": name, "accepted": ok})
                return value

            lease = step("claude claims fix-add", True, writer.call("claim_task", task="fix-add"))
            step("codex claims the same task", False, reviewer.call("claim_task", task="fix-add"))
            (writer_tree / "add.py").write_text("def add(a, b):\n    return a + b\n")
            handoff = {"task": "fix-add", "generation": lease["generation"], "target": "codex",
                       "summary": "Fixed the operator",
                       "checks": [{"name": "add", "result": "pass", "evidence": "add(2, 3) == 5"}]}
            step("claude hands off uncommitted work", False, writer.call("hand_off_task", **handoff))
            git(writer_tree, "commit", "-qam", "Fix add")
            sent = step("claude hands off the commit", True, writer.call("hand_off_task", **handoff))
            step("claude finishes after giving it away", False,
                 writer.call("finish_task", task="fix-add", generation=lease["generation"]))
            step("codex reads it at the wrong commit", False, reviewer.call("receive_handoff", id=sent["id"]))
            entry = step("codex lists its inbox", True, reviewer.call("list_inbox"))["handoffs"][0]
            git(reviewer_tree, "checkout", "-q", entry["revision"])
            received = step("codex reads it at the right commit", True,
                            reviewer.call("receive_handoff", id=entry["id"], required_checks=["add"]))
            assert received["review"]["ready_for_review"]
            # The reviewer reruns the check instead of trusting the report.
            subprocess.run([sys.executable, "-c", "from add import add; assert add(2, 3) == 5"],
                           cwd=reviewer_tree, check=True)
            step("codex finishes", True,
                 reviewer.call("finish_task", task="fix-add", generation=received["generation"]))
        finally:
            writer.close()
            reviewer.close()
    return {"server_processes": 2, "model_calls": 0, "steps": steps}


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))

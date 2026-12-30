"""Offline protocol and behaviour tests; no model or network is used."""
import io
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bridge_mcp
from bridge_mcp import MAX_MESSAGE, PROTOCOLS, TOOLS, Worker, handle, serve

ROOT = Path(__file__).resolve().parent


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=Example",
                           "-c", "user.email=example@example.invalid", "-c", "commit.gpgsign=false", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


class McpTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        (self.repo / "file.txt").write_text("one\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-qm", "one")
        self.db = self.root / "ledger.db"
        self.claude = Worker(self.db, "claude", self.repo)
        self.codex = Worker(self.db, "codex", self.repo)

    def call(self, worker, name, **arguments):
        response = handle(worker, {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                   "params": {"name": name, "arguments": arguments}})
        result = response["result"]
        self.assertEqual(json.loads(result["content"][0]["text"]), result["structuredContent"])
        return result["isError"], result["structuredContent"]

    def ok(self, worker, name, **arguments):
        failed, value = self.call(worker, name, **arguments)
        self.assertFalse(failed, value)
        return value

    def refused(self, worker, name, **arguments):
        failed, value = self.call(worker, name, **arguments)
        self.assertTrue(failed, value)
        return value["error"]

    def test_full_handoff(self):
        lease = self.ok(self.claude, "claim_task", task="t")
        self.assertIn("unavailable", self.refused(self.codex, "claim_task", task="t"))
        sent = self.ok(self.claude, "hand_off_task", task="t", generation=lease["generation"], target="codex",
                       summary="Please review", checks=[{"name": "unit", "result": "pass", "evidence": "ran"}])
        self.assertEqual(sent["revision"], git(self.repo, "rev-parse", "HEAD"))
        self.assertIn("Stop work", self.refused(self.claude, "finish_task", task="t", generation=1))
        entry = self.ok(self.codex, "list_inbox")["handoffs"][0]
        self.assertEqual(entry["revision"], sent["revision"])
        got = self.ok(self.codex, "receive_handoff", id=entry["id"], required_checks=["unit"])
        self.assertTrue(got["review"]["ready_for_review"])
        self.assertFalse(got["review"]["authorized_to_deploy"])
        self.ok(self.codex, "finish_task", task="t", generation=got["generation"])
        self.assertEqual(self.ok(self.codex, "bridge_status")["tasks"]["done"], 1)

    def test_dirty_repository_cannot_hand_off(self):
        self.ok(self.claude, "claim_task", task="t")
        (self.repo / "file.txt").write_text("changed\n")
        self.assertIn("commit", self.refused(self.claude, "hand_off_task", task="t", generation=1,
                                             target="codex", summary="x"))
        self.ok(self.claude, "renew_task", task="t", generation=1)

    def test_receiver_at_other_commit_is_refused(self):
        self.ok(self.claude, "claim_task", task="t")
        sent = self.ok(self.claude, "hand_off_task", task="t", generation=1, target="codex", summary="x")
        (self.repo / "file.txt").write_text("two\n")
        git(self.repo, "commit", "-qam", "two")
        self.assertIn(sent["revision"], self.refused(self.codex, "receive_handoff", id=sent["id"]))
        git(self.repo, "checkout", "-q", sent["revision"])
        self.ok(self.codex, "receive_handoff", id=sent["id"])

    def test_not_a_repository(self):
        worker = Worker(self.db, "claude", self.root)
        self.ok(worker, "claim_task", task="t")
        self.assertIn("not a readable Git repository",
                      self.refused(worker, "hand_off_task", task="t", generation=1, target="codex", summary="x"))

    def test_release_memory_and_bad_arguments(self):
        self.ok(self.claude, "claim_task", task="t")
        self.ok(self.claude, "release_task", task="t", generation=1, note="stopped")
        self.assertEqual(self.ok(self.codex, "claim_task", task="t")["generation"], 2)
        self.ok(self.claude, "remember", namespace="n", key="k", value="v")
        self.assertEqual(self.ok(self.codex, "recall", namespace="n", key="k"), {"value": "v"})
        self.assertIn("agent", self.refused(self.claude, "claim_task", task="x", agent="codex"))
        self.assertIn("task", self.refused(self.claude, "claim_task"))
        for bad in ({"task": 7}, {"task": "x", "ttl": "9"}, {"task": "x", "ttl": 0}):
            self.refused(self.claude, "claim_task", **bad)
        self.refused(self.claude, "hand_off_task", task="t", generation=1, target="codex", summary="x", checks=3)
        self.assertEqual(self.refused(self.claude, "remember", namespace="n", key="k", value="private\ud800"),
                         "Text must be valid Unicode")
        self.assertIn("already held", self.refused(self.codex, "claim_task", task="t"))

    def test_negotiation_and_errors(self):
        def ask(method, params=None, **extra):
            return handle(self.claude, {"jsonrpc": "2.0", "id": 5, "method": method, "params": params or {}, **extra})
        for wanted, expected in ((PROTOCOLS[-1], PROTOCOLS[-1]), ("1999-01-01", PROTOCOLS[0]), (["x"], PROTOCOLS[0])):
            self.assertEqual(ask("initialize", {"protocolVersion": wanted})["result"]["protocolVersion"], expected)
        self.assertEqual(ask("ping")["result"], {})
        self.assertEqual({t["name"] for t in ask("tools/list")["result"]["tools"]}, set(TOOLS))
        self.assertEqual(ask("nope")["error"]["code"], -32601)
        self.assertEqual(ask("tools/call", {"name": "call"})["error"]["code"], -32602)
        self.assertEqual(handle(self.claude, [])["error"]["code"], -32600)
        self.assertEqual(ask(7)["error"]["code"], -32600)
        self.assertIsNone(handle(self.claude, {"jsonrpc": "2.0", "id": 5, "result": {}}))
        self.assertIsNone(handle(self.claude, {"jsonrpc": "2.0", "method": "notifications/initialized"}))

    def test_stream_recovers_from_bad_input(self):
        ping = b'{"jsonrpc":"2.0","id":1,"method":"ping"}\n'
        out = io.BytesIO()
        serve(self.claude, io.BytesIO(b"not json\n\n" + b"x" * (MAX_MESSAGE + 10) + b"\n" + ping), out)
        replies = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual([r.get("error", {}).get("code") for r in replies], [-32700, -32600, None])

    def test_default_database_is_private(self):
        with patch.dict("os.environ", {"AGENTBRIDGE_DB": ""}), patch("pathlib.Path.home", return_value=self.root):
            path = bridge_mcp._database(None)
        self.assertEqual(path, self.root / ".agentbridge" / "ledger.db")
        self.assertTrue(path.parent.is_dir())

    def test_versions_and_plugin_agree(self):
        version = re.search(r'^version = "(.+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M)[1]
        self.assertEqual(bridge_mcp.VERSION, version)
        plugin = ROOT / "plugins" / "agentbridge"
        manifest = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"].replace("-alpha.", "a"), version)
        server = json.loads((plugin / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["agentbridge"]
        self.assertEqual(server["command"], "agentbridge-mcp")

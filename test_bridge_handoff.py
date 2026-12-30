import json
import unittest
from bridge_handoff import handoff, command_preview

class HandoffTests(unittest.TestCase):
    def test_portable(self):
        record = json.loads(handoff("fix", "claude", "codex", ["abc", "abc"], 3))
        self.assertEqual(record["context"], ["abc"])
        self.assertEqual(record["target"], "codex")
    def test_preview(self):
        self.assertEqual(command_preview("claude"), ["claude"])
    def test_invalid_target(self):
        with self.assertRaises(ValueError):
            handoff("fix", "claude", "unknown", [])

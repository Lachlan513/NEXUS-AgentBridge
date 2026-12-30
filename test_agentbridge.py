import tempfile
import unittest
from pathlib import Path
from agentbridge import Ledger

class LedgerTests(unittest.TestCase):
    def test_ownership_and_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.db"
            ledger = Ledger(path)
            self.assertTrue(ledger.claim("task", "agent-a"))
            self.assertFalse(ledger.claim("task", "agent-b"))
            self.assertFalse(ledger.finish("task", "agent-b"))
            self.assertTrue(ledger.finish("task", "agent-a", "tested"))
            self.assertFalse(ledger.finish("task", "agent-a"))
            self.assertEqual(Ledger(path).tasks(), [("task", "agent-a", "done", "tested")])

if __name__ == "__main__":
    unittest.main()

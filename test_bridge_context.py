import unittest
from bridge_context import select_context

class ContextTests(unittest.TestCase):
    def test_deduplication(self):
        self.assertEqual(select_context(["abc", "abc", "de"], 5), ["abc", "de"])
    def test_utf8_budget(self):
        self.assertEqual(select_context(["é", "x"], 1), ["x"])
    def test_negative_budget(self):
        with self.assertRaises(ValueError):
            select_context([], -1)

import unittest
from demo_workflow import demo


class DemoTests(unittest.TestCase):
    def test_offline_demo(self):
        result = demo()
        self.assertEqual(result["provider_calls"], 0)
        self.assertEqual(result["tasks"][0][2], "done")
        self.assertEqual(len(result["handoff"]["context"]), 2)
        self.assertEqual([event[1] for event in result["events"]],
                         ["claim", "transfer", "finish"])

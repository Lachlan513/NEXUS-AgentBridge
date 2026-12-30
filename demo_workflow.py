"""Run a complete offline handoff demonstration using fictional tasks."""
import json
import tempfile
from pathlib import Path
from agentbridge import Ledger
from bridge_handoff import handoff


def demo():
    with tempfile.TemporaryDirectory() as root:
        ledger = Ledger(Path(root) / "demo.db")
        if not ledger.claim("sample-issue", "claude") or ledger.claim("sample-issue", "codex"):
            raise RuntimeError("Unexpected claim outcome")
        ledger.remember("demo", "decision", "Keep the public API backward compatible.")
        context = [ledger.recall("demo", "decision"), "Tests still pending.", "Tests still pending."]
        record = json.loads(handoff("sample-issue", "claude", "codex", context))
        if not ledger.transfer("sample-issue", "claude", "codex", "Run regression tests"):
            raise RuntimeError("Transfer failed")
        if not ledger.finish("sample-issue", "codex", "Simulated completion"):
            raise RuntimeError("Completion failed")
        return {"simulation": True, "provider_calls": 0, "handoff": record,
                "tasks": ledger.tasks(), "events": ledger.events("sample-issue")}


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))

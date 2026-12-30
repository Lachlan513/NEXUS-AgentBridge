"""Demonstrate explicit transfer, stale-worker rejection and a reported-evidence gate.

Run from source using an installed AgentBridge package. All values are fictional.
"""
import json
import tempfile
from pathlib import Path

from agentbridge import Ledger
from bridge_checkpoint import create_checkpoint, evaluate_checkpoint


def demo():
    with tempfile.TemporaryDirectory() as root:
        db = Ledger(Path(root)/"demo.db")
        first = db.claim_lease("example", "claude", ttl=60)
        if first is None:
            raise RuntimeError("Initial claim failed")
        second = db.transfer_lease("example", "claude", first["generation"], "codex",
                                   ttl=60, note="Review sample change")
        if second is None:
            raise RuntimeError("Transfer failed")
        stale_rejected = not db.finish_lease("example", "claude", first["generation"])
        spec = {"task": "example", "source": "claude", "target": "codex",
                "revision": "1"*40, "summary": "Fictional revision and check",
                "checks": [{"name": "unit", "result": "unknown", "evidence": "Not run"}],
                "context": ["Review the API.", "Review the API."]}
        packet = create_checkpoint(spec)
        gate = evaluate_checkpoint(packet, ["unit"], expected_revision="1"*40)
        if not stale_rejected or gate["ready_for_review"]:
            raise RuntimeError("Expected stale worker and missing evidence to be blocked")
        if not db.release_lease("example", "codex", second["generation"], "Wait for actual tests"):
            raise RuntimeError("Release failed")
        return {"simulation": True, "stale_worker_rejected": stale_rejected,
                "review_gate": gate, "ledger": db.status()}


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))

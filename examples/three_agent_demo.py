"""Offline fictional Claude → Codex → local reviewer integration."""
import json
import tempfile
from pathlib import Path

from bridge_checkpoint import create_checkpoint, evaluate_checkpoint
from bridge_exchange import Exchange
from bridge_admin import backup, import_usage


def demo():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "ledger.db"
        db = Exchange(path)
        revision = "a"*64  # Fictional; no actual Git or provider calls.
        db.claim_lease("example", "claude")
        for generation, sender, receiver in [(1,"claude","codex"),(2,"codex","local")]:
            raw = create_checkpoint({"task":"example","source":sender,"target":receiver,
                                     "revision":revision,"summary":"Fictional review",
                                     "checks":[{"name":"unit","result":"pass",
                                                "evidence":"Synthetic fixture, not CI"}],
                                     "context":["Review this fictional change","Review this fictional change"]})
            receipt = db.deliver(raw,generation,expected_revision=revision)
            assert receipt is not None
            incoming = db.receive(receiver,receipt["id"],expected_revision=revision)
            review = evaluate_checkpoint(incoming,["unit"],expected_revision=revision)
            assert review["ready_for_review"] and not review["authorized_to_deploy"]
        assert db.finish_lease("example","local",3)
        import_usage(path,json.dumps([{"id":"demo","source":"synthetic","agent":"local",
                                      "input_tokens":10,"output_tokens":5}]).encode())
        assert backup(path, Path(tmp)/"backup.db")["verified"]
        return {"synthetic":True,"status":db.status(),"provider_calls":0,"usage":db.usage_summary()}


if __name__ == "__main__":
    print(json.dumps(demo(),indent=2))

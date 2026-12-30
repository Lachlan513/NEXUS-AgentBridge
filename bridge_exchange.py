"""Durable revision-bound handoffs for cooperative agents sharing a local ledger."""
import argparse
import hashlib
import json
import sqlite3
import sys
from contextlib import closing

from agentbridge import Ledger, _label
from bridge_checkpoint import MAX_BYTES, verify_checkpoint


class Exchange(Ledger):
    """Transfer lease ownership and store a checkpoint in one transaction."""

    def __init__(self, path):
        super().__init__(path)
        with closing(self._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS handoff_inbox (
                id TEXT PRIMARY KEY, task TEXT NOT NULL, source TEXT NOT NULL,
                target TEXT NOT NULL, generation INTEGER NOT NULL,
                expires_at INTEGER NOT NULL, checkpoint BLOB NOT NULL,
                UNIQUE(task,generation))""")

    def deliver(self, raw, generation, *, expected_revision, ttl=300):
        """Return a receipt, or None if the expected sender lease is no longer valid.

        An identical retry returns the historical receipt, without renewing the
        lease. Check the inbox/current lease before acting on a receipt.
        """
        self._generation(generation)
        self._ttl(ttl)
        payload = verify_checkpoint(raw, MAX_BYTES, expected_revision)
        if expected_revision is None:
            raise ValueError("Expected revision required")
        task, source, target = (payload[k] for k in ("task", "source", "target"))
        next_generation = generation + 1
        self._generation(next_generation)
        message_id = hashlib.sha256(str(generation).encode() + b":" + raw).hexdigest()
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT generation,expires_at FROM handoff_inbox WHERE id=?",
                             (message_id,)).fetchone()
            if old is not None:
                return {"id": message_id, "generation": old[0], "expires_at": old[1], "replayed": True}
            now = self._now(db)
            if not self._valid_lease(db, task, source, generation, now):
                return None
            expires_at = now + ttl
            db.execute("UPDATE tasks SET owner=?,note=? WHERE id=?",
                       (target, payload["summary"], task))
            db.execute("UPDATE task_leases SET generation=?,expires_at=? WHERE task=?",
                       (next_generation, expires_at, task))
            db.execute("INSERT INTO handoff_inbox VALUES (?,?,?,?,?,?,?)",
                       (message_id, task, source, target, next_generation, expires_at, raw))
            self._event(db, task, "checkpoint-transfer", source, message_id)
            return {"id": message_id, "generation": next_generation,
                    "expires_at": expires_at, "replayed": False}

    def inbox(self, target, *, limit=50):
        """List only metadata (including the revision) for handoffs whose recipient still owns that generation."""
        _label(target)
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid inbox limit")
        with closing(self._connect()) as db:
            now = self._now(db)
            rows = db.execute("""
                SELECT i.id,i.task,i.source,i.generation,l.expires_at,i.checkpoint
                FROM handoff_inbox i JOIN tasks t ON i.task=t.id
                JOIN task_leases l ON l.task=t.id
                WHERE i.target=? AND t.owner=i.target AND t.status='active'
                AND l.generation=i.generation AND l.expires_at>?
                ORDER BY i.task LIMIT ?""", (target, now, limit)).fetchall()
        return [{**dict(zip(("id","task","source","generation","expires_at"), row)),
                 "revision": verify_checkpoint(row[5], MAX_BYTES)["revision"]} for row in rows]

    def receive(self, target, message_id, *, expected_revision):
        """Return an active recipient's verified envelope; no command is executed."""
        _label(target)
        _label(message_id)
        if expected_revision is None:
            raise ValueError("Expected revision required")
        with closing(self._connect()) as db:
            row = db.execute("""
                SELECT i.checkpoint FROM handoff_inbox i JOIN tasks t ON i.task=t.id
                JOIN task_leases l ON l.task=t.id
                WHERE i.id=? AND i.target=? AND t.owner=i.target AND t.status='active'
                AND l.generation=i.generation AND l.expires_at>?""",
                (message_id, target, self._now(db))).fetchone()
        if row is None:
            return None
        verify_checkpoint(row[0], MAX_BYTES, expected_revision)
        return row[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    send = sub.add_parser("deliver")
    send.add_argument("generation", type=int)
    send.add_argument("--expect-revision", required=True)
    send.add_argument("--ttl", type=int, default=300)
    inbox = sub.add_parser("inbox")
    inbox.add_argument("target")
    inbox.add_argument("--limit", type=int, default=50)
    receive = sub.add_parser("receive")
    receive.add_argument("target")
    receive.add_argument("id")
    receive.add_argument("--expect-revision", required=True)
    args = parser.parse_args(argv)
    try:
        exchange = Exchange(args.db)
        if args.command == "deliver":
            result = exchange.deliver(sys.stdin.buffer.read(MAX_BYTES + 1), args.generation,
                                      expected_revision=args.expect_revision, ttl=args.ttl)
        elif args.command == "inbox":
            result = exchange.inbox(args.target, limit=args.limit)
        else:
            result = exchange.receive(args.target, args.id, expected_revision=args.expect_revision)
            if result is not None:
                sys.stdout.buffer.write(result)
                return 0
        print(json.dumps(result))
        return 1 if result is None else 0
    except (ValueError, TypeError, OSError, sqlite3.Error) as exc:
        print(f"Exchange failed: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

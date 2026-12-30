"""Local ledger maintenance, deduplicated usage import, and environment checks."""
import argparse
import json
import os
import shutil
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from agentbridge import Ledger, _label
from bridge_checkpoint import _unique_pairs

MAX_IMPORT = 1048576


def backup(source, destination):
    """Use SQLite's online backup API; refuse to overwrite any destination."""
    source = Path(source).resolve(strict=True)
    target = Path(destination).absolute()
    if not source.is_file():
        raise ValueError("Expected database file")
    # Reserve an exclusive, owner-only destination; no existing files overwritten.
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src:
            with closing(sqlite3.connect(target)) as dst:
                src.backup(dst)
                if dst.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    raise ValueError("Backup integrity check failed")
        return {"verified": True, "bytes": target.stat().st_size}
    except BaseException:
        target.unlink(missing_ok=True)
        raise


def import_usage(path, raw):
    """Atomically import normalized JSON records, ignoring identical event retries.

    IDs and counts come from the caller; this is not automatic provider metering.
    A conflicting reused ID aborts the entire import.
    """
    if not isinstance(raw, bytes) or len(raw) > MAX_IMPORT:
        raise ValueError("Import exceeds byte budget")
    try:
        rows = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("Invalid usage JSON") from exc
    if not isinstance(rows, list) or len(rows) > 1000:
        raise ValueError("Expected up to 1000 usage records")
    normalized = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id","agent","source","input_tokens","output_tokens"}:
            raise ValueError("Unexpected usage fields")
        for key in ("id","agent","source"):
            _label(row[key])
            if len(row[key]) > 256:
                raise ValueError("Label too long")
        for key in ("input_tokens","output_tokens"):
            if type(row[key]) is not int or not 0 <= row[key] <= 2**53-1:
                raise ValueError("Invalid token count")
        normalized.append(tuple(row[k] for k in ("source","id","agent","input_tokens","output_tokens")))
    ledger = Ledger(path)
    inserted = 0
    with closing(ledger._connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS usage_imports (
            source TEXT NOT NULL,id TEXT NOT NULL,agent TEXT NOT NULL,
            input_tokens INTEGER NOT NULL,output_tokens INTEGER NOT NULL,
            PRIMARY KEY(source,id))""")
        for source, event_id, agent, input_count, output_count in normalized:
            old = db.execute("SELECT agent,input_tokens,output_tokens FROM usage_imports WHERE source=? AND id=?",
                             (source,event_id)).fetchone()
            if old is not None:
                if old != (agent,input_count,output_count):
                    raise ValueError("Conflicting usage record")
                continue
            db.execute("INSERT INTO usage_imports VALUES (?,?,?,?,?)",
                       (source,event_id,agent,input_count,output_count))
            db.execute("INSERT INTO usage(agent,input_tokens,output_tokens,source) VALUES (?,?,?,?)",
                       (agent,input_count,output_count,source))
            inserted += 1
    return {"inserted": inserted, "duplicates": len(normalized)-inserted, "provenance": "caller-supplied"}


def doctor():
    """Availability only: never invoke providers or inspect credentials."""
    return {"python": ".".join(map(str,sys.version_info[:3])), "sqlite": sqlite3.sqlite_version,
            "git_available": shutil.which("git") is not None,
            "providers": {name: shutil.which(name) is not None for name in ("claude","codex")},
            "network_used": False, "provider_compatibility_verified": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    p = sub.add_parser("backup")
    p.add_argument("source")
    p.add_argument("destination")
    p = sub.add_parser("import-usage")
    p.add_argument("--db", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            result = doctor()
        elif args.command == "backup":
            result = backup(args.source, args.destination)
        else:
            result = import_usage(args.db, sys.stdin.buffer.read(MAX_IMPORT + 1))
        print(json.dumps(result))
        return 0
    except (ValueError, TypeError, OSError, sqlite3.Error) as exc:
        print(f"Maintenance failed: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

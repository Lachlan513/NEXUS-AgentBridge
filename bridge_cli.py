"""Local coordination command line interface."""
import argparse
import json
from agentbridge import Ledger

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="agentbridge.db")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("claim", "finish"):
        p = sub.add_parser(command)
        p.add_argument("task")
        p.add_argument("owner")
        if command == "finish":
            p.add_argument("--note", default="")
    sub.add_parser("list")
    args = parser.parse_args()
    ledger = Ledger(args.db)
    if args.command == "list":
        print(json.dumps(ledger.tasks()))
        return 0
    ok = ledger.claim(args.task, args.owner) if args.command == "claim" else ledger.finish(args.task, args.owner, args.note)
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())

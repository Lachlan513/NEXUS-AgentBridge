"""Local task coordination and explicit agent handoffs."""
import argparse
import json
import sys
from agentbridge import Ledger
from bridge_handoff import handoff
from bridge_runner import run_agent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="agentbridge.db")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("claim", "finish", "release", "transfer"):
        p = sub.add_parser(command)
        p.add_argument("task")
        p.add_argument("owner")
        if command == "transfer":
            p.add_argument("target")
        if command != "claim":
            p.add_argument("--note", default="")
    sub.add_parser("list")
    sub.add_parser("usage")
    p = sub.add_parser("events")
    p.add_argument("task")
    for command in ("remember", "recall", "forget"):
        p = sub.add_parser(command)
        p.add_argument("namespace")
        p.add_argument("key")
        if command == "remember":
            p.add_argument("value")
    p = sub.add_parser("record-usage")
    p.add_argument("agent")
    p.add_argument("input_tokens", type=int)
    p.add_argument("output_tokens", type=int)
    p.add_argument("--source", required=True)
    p = sub.add_parser("handoff")
    p.add_argument("task")
    p.add_argument("source")
    p.add_argument("target", choices=("claude", "codex", "local"))
    p.add_argument("--context", action="append", default=[])
    p.add_argument("--budget", type=int, default=8192)
    p = sub.add_parser("run")
    p.add_argument("target", choices=("claude", "codex"))
    p.add_argument("--execute", action="store_true")
    p.add_argument("--workdir")
    p.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args(argv)
    if args.command == "handoff":
        print(handoff(args.task, args.source, args.target, args.context, args.budget))
        return 0
    if args.command == "run":
        # Prompt on stdin, not command line or automatic project discovery.
        result = run_agent(args.target, sys.stdin.read(), execute=args.execute,
                           workdir=args.workdir, timeout=args.timeout)
        print(json.dumps(result))
        return int(bool(result.get("returncode", 0)))
    ledger = Ledger(args.db)
    if args.command in ("list", "usage", "events", "recall"):
        value = {"list": lambda: ledger.tasks(),
                 "usage": lambda: ledger.usage_summary(),
                 "events": lambda: ledger.events(args.task),
                 "recall": lambda: ledger.recall(args.namespace, args.key)}[args.command]()
        print(json.dumps(value))
        return 0
    if args.command == "remember":
        ledger.remember(args.namespace, args.key, args.value)
        return 0
    if args.command == "forget":
        return 0 if ledger.forget(args.namespace, args.key) else 1
    if args.command == "record-usage":
        ledger.record_usage(args.agent, args.input_tokens, args.output_tokens, args.source)
        return 0
    if args.command == "claim":
        ok = ledger.claim(args.task, args.owner)
    elif args.command == "transfer":
        ok = ledger.transfer(args.task, args.owner, args.target, args.note)
    elif args.command == "release":
        ok = ledger.release(args.task, args.owner, args.note)
    else:
        ok = ledger.finish(args.task, args.owner, args.note)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

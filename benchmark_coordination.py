"""Reproducible local coordination benchmark: no model, network or token claims.

Measures lease latency, correctness when processes race for the same tasks, and MCP
round trips through a real server process. Prints one JSON document. Runs in seconds.
"""
import argparse
import json
import multiprocessing
import os
import platform
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from agentbridge import Ledger
from bridge_mcp import VERSION, tool_definitions


def summary(seconds):
    ordered = sorted(seconds)
    return {"samples": len(ordered), "median_ms": round(statistics.median(ordered) * 1000, 3),
            "p95_ms": round(ordered[int(len(ordered) * 0.95) - 1] * 1000, 3)}


def timed(function):
    start = time.perf_counter()
    result = function()
    return time.perf_counter() - start, result


def lease_cycle(path, count):
    ledger, samples = Ledger(path), []
    for number in range(count):
        def cycle():
            lease = ledger.claim_lease(f"cycle-{number}", "worker")
            return ledger.finish_lease(f"cycle-{number}", "worker", lease["generation"])
        elapsed, ok = timed(cycle)
        assert ok
        samples.append(elapsed)
    return summary(samples)


def _race(path, name, tasks, barrier, results):
    ledger = Ledger(path)
    barrier.wait(timeout=60)
    results.put([task for task in range(tasks) if ledger.claim_lease(f"race-{task}", name)])


def contention(path, workers, tasks):
    Ledger(path)
    context = multiprocessing.get_context("spawn")
    barrier, results = context.Barrier(workers + 1), context.Queue()
    processes = [context.Process(target=_race, args=(path, f"worker-{n}", tasks, barrier, results))
                 for n in range(workers)]
    for process in processes:
        process.start()
    barrier.wait(timeout=60)
    elapsed, wins = timed(lambda: [task for _ in processes for task in results.get(timeout=60)])
    for process in processes:
        process.join(timeout=30)
    return {"processes": workers, "tasks": tasks, "attempts": workers * tasks,
            "tasks_claimed_once": sum(wins.count(task) == 1 for task in range(tasks)),
            "duplicate_claims": len(wins) - len(set(wins)), "seconds": round(elapsed, 3)}


def mcp_round_trips(path, count):
    process = subprocess.Popen([sys.executable, "-m", "bridge_mcp", "--db", str(path)],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def ask(method, params):
        request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        process.stdin.write(json.dumps(request).encode() + b"\n")
        process.stdin.flush()
        return json.loads(process.stdout.readline())["result"]

    try:
        startup, _ = timed(lambda: ask("initialize", {"protocolVersion": "2025-06-18"}))
        samples = []
        for number in range(count):
            call = {"name": "claim_task", "arguments": {"task": f"mcp-{number}"}}
            elapsed, result = timed(lambda: ask("tools/call", call))
            assert not result["isError"]
            samples.append(elapsed)
    finally:
        process.stdin.close()
        process.wait(timeout=10)
        process.stdout.close()
    return {"startup_ms": round(startup * 1000, 1), "claim_task": summary(samples),
            "tool_definitions_bytes": len(json.dumps(tool_definitions(), separators=(",", ":")).encode())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=300)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--tasks", type=int, default=50)
    args = parser.parse_args()
    if min(args.samples, args.workers, args.tasks) < 2:
        parser.error("values must be at least 2")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        result = {"version": VERSION,
                  "environment": {"system": platform.system(), "machine": platform.machine(),
                                  "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
                                  "cpus": os.cpu_count()},
                  "lease_claim_and_finish": lease_cycle(root / "cycle.db", args.samples),
                  "contention": contention(root / "race.db", args.workers, args.tasks),
                  "mcp": mcp_round_trips(root / "mcp.db", args.samples), "model_tokens_measured": False}
    print(json.dumps(result))
    return 0 if result["contention"]["tasks_claimed_once"] == args.tasks else 1


if __name__ == "__main__":
    raise SystemExit(main())

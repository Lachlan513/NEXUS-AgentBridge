"""Portable, bounded handoff records for manually invoked coding agents."""
import json
from bridge_context import select_context

def handoff(task, source, target, chunks, budget=8192):
    if target not in ("claude", "codex", "local"):
        raise ValueError("Unsupported target")
    return json.dumps({"version": 1, "task": task, "source": source,
                       "target": target, "context": select_context(chunks, budget)},
                      ensure_ascii=False)

def command_preview(target):
    """Return a suggested command; never execute it or send data."""
    commands = {"claude": ["claude"], "codex": ["codex"], "local": []}
    return commands[target]

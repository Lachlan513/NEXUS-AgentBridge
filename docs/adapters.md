# Agent adapters

For interactive work, prefer the [MCP integration](claude-code.md). This page covers the older opt-in runner that starts a provider CLI once.

Two supported experimental command patterns are Claude Code's `claude -p` and Codex's `codex exec -`. They require installed, appropriately authenticated CLIs for live usage.

Preview without executing:

```sh
printf 'Review a fictional example' | agentbridge run claude
printf 'Review a fictional example' | agentbridge run codex
```

Python API:

```python
from bridge_runner import run_agent
print(run_agent("claude", "Review a fictional example"))
```

With live mode explicitly enabled, the runner invokes the provider using stdin and a user-selected working directory. For example, from a disposable test repository:

```sh
printf 'Explain this example without modifying files' | agentbridge run codex --execute --workdir . --timeout 120
```

**Live execution may consume paid allowance, transmit the prompt and access or modify files under the provider's configured permissions.** The wrapper is not a sandbox, spending control or automated task scheduler. Only run in a trusted disposable environment, review provider permission settings and prompts first. The timeout bounds the direct child process, not every possible descendant or remote job. Print/output logs may contain private text.

The tests mock subprocess execution to verify command construction and opt-in behavior; they do not certify live provider compatibility.

For token accounting, enter actual provider-reported counts when available:

```sh
agentbridge --db demo.db record-usage claude 100 25 --source example
agentbridge --db demo.db usage
```

The above values are fictional examples. Keep source labels distinct and never treat manual or synthetic inputs as verified provider telemetry.

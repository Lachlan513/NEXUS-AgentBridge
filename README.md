# NEXUS AgentBridge

[![Tests](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/workflows/test.yml/badge.svg)](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/workflows/test.yml)
[![PyPI](https://img.shields.io/pypi/v/nexus-agentbridge?include_prereleases)](https://pypi.org/project/nexus-agentbridge/)

AgentBridge stops coding agents that share a machine from working on the same task, and lets one agent hand another an exact Git commit with a truthful check report. It keeps this in one local SQLite file. It has no third-party runtime dependencies, makes no network calls and needs no API key.

Status: alpha. Read the [limitations](#limitations) before relying on it.

## Use it with Claude Code

Install the package so that `agentbridge-mcp` is on your PATH (Python 3.10+, Git):

```sh
pipx install nexus-agentbridge==0.4.0a1
```

`python -m pip install nexus-agentbridge==0.4.0a1` in a virtual environment also works if you start Claude Code from that environment. Then add the plugin inside Claude Code 2.1.275 or later:

```text
/plugin install agentbridge --marketplace Lachlan513/NEXUS-AgentBridge
```

Or register only the MCP server, without the plugin's skill:

```sh
claude mcp add --scope user agentbridge -- agentbridge-mcp
```

Now ask, for example: *"Claim the task fix-login with agentbridge, then fix it."* A second session that tries to claim `fix-login` is refused until the first one finishes, releases it, hands it off or lets the lease expire.

Give each concurrent session its own worker name with `AGENTBRIDGE_AGENT=reviewer claude`. The [Claude Code guide](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/claude-code.md) covers worktrees, the tools, other MCP clients and troubleshooting.

## See two agents interoperate, offline

```sh
git clone https://github.com/Lachlan513/NEXUS-AgentBridge.git
cd NEXUS-AgentBridge
python -m pip install .
python examples/mcp_two_agents.py
```

The script starts two real server processes with separate Git worktrees and passes a bug fix between them. It shows five accepted steps and four refusals: a duplicate claim, a handoff of uncommitted work, a finish by the previous owner, and a read at the wrong commit. It plays both agents itself, so no model runs.

## What it does

- **Task leases.** One winner per task, with expiry, renewal and a generation number that stops a stale worker from changing a task it has lost.
- **Commit-bound handoffs.** A handoff changes ownership and stores the checkpoint in one transaction. Through MCP, the commit is read from Git and uncommitted work is refused.
- **Review gate.** Fails when a required check is missing, skipped or failed, when the commit differs or when the worktree is dirty.
- **Shared notes and history.** Namespaced notes, an event log per task, usage counts you supply, and verified backups.
- **Interfaces.** MCP server, Claude Code plugin, command line and Python API.

## Use the command line

```sh
agentbridge --db demo.db lease-claim review-42 claude --ttl 300
agentbridge --db demo.db lease-transfer review-42 claude 1 codex --note "Review change"
agentbridge --db demo.db lease-finish review-42 codex 2
agentbridge --db demo.db events review-42
```

The number is the generation returned by the previous command. The [quickstart](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/quickstart.md) continues from here.

## Evidence

- [Compatibility](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/compatibility.md): what was tested, where, and what was not.
- [Benchmarks](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/benchmarks.md): measured latency and claim correctness, with the command to repeat them.
- [Ecosystem impact](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/ecosystem-impact.md): measured adoption, which is currently none outside the maintainer.

## Limitations

- Coordination is cooperative. Worker names are not identities, and AgentBridge cannot stop an agent from editing files after its lease expires.
- Check results in a handoff are what the sender reported. Rerun the checks that matter.
- The database is not encrypted or tamper-proof. Keep secrets out of it, and keep it on a local disk.
- It does not schedule or start agents, sandbox them or limit their spending. `agentbridge run --execute` inherits the provider's own permissions.
- Token savings and effects on real development speed have not been measured.

See [security](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/SECURITY.md) for the full boundaries.

## More

[Architecture](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/architecture.md) ·
[Leases](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/leases.md) ·
[Checkpoints](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/checkpoints.md) ·
[Integrations](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/integrations.md) ·
[Maintenance](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/maintenance.md) ·
[Project origin](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/project-origin.md) ·
[Roadmap](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/docs/roadmap.md) ·
[Changelog](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/CHANGELOG.md) ·
[Contributing](https://github.com/Lachlan513/NEXUS-AgentBridge/blob/main/CONTRIBUTING.md)

Apache-2.0. An independent project, not affiliated with or endorsed by Anthropic or OpenAI.

# NEXUS AgentBridge

Local coordination for AI-assisted software development. AgentBridge provides a SQLite task ledger, duplicate claim prevention, bounded context deduplication and portable handoff records for Claude Code, Codex and local agents.

## Install

Requires Python 3.10 or later.

```sh
git clone https://github.com/Lachlan513/NEXUS-AgentBridge.git
cd NEXUS-AgentBridge
python -m pip install .
agentbridge --db demo.db claim issue-1 claude
agentbridge --db demo.db list
python -m unittest discover -v
python benchmark_context.py
```

See [quickstart](docs/quickstart.md), [roadmap](docs/roadmap.md), [contributing](CONTRIBUTING.md) and [security](SECURITY.md).

## Scope

Early prototype. Agent labels are not authenticated identities. Handoffs are manual; no provider calls or automatic execution occur. Context budgets measure UTF-8 bytes, not model tokens. The benchmark uses synthetic input. Keep databases and secrets out of version control. No performance, adoption or provider approval claims are made.

# NEXUS AgentBridge

[![Tests](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/workflows/test.yml/badge.svg)](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/workflows/test.yml)

A lightweight, local-first coordination layer for developers using more than one AI coding agent. Keep work ownership, handoff context and project decisions in one SQLite database instead of reconstructing session state from scratch.

## What works today

- Atomic task claims, transfers, releases and completion; simultaneous claims have a single winner.
- Task event history and recovery notes, persistent namespaced memory.
- Portable JSON handoff records with exact-string deduplication and UTF-8 byte budgets.
- Caller-supplied token count accounting, grouped by agent and source.
- Experimental Claude Code and Codex CLI adapters with explicit opt-in execution, timeouts and dry-run previews.
- Installable Python CLI, offline example, unit tests and a reproducible synthetic context benchmark.

The core has no third-party runtime dependencies and no network calls. A provider CLI is invoked only when explicitly requested.

## Install from source

Python 3.10+; use a virtual environment.

```sh
git clone https://github.com/Lachlan513/NEXUS-AgentBridge.git
cd NEXUS-AgentBridge
python -m venv .venv
source .venv/bin/activate
python -m pip install .
```

On Windows PowerShell activate with `.venv\Scripts\Activate.ps1`.

## Get started offline

```sh
python demo_workflow.py
agentbridge --db demo.db claim issue-1 claude
agentbridge --db demo.db handoff issue-1 claude codex --context "Tests pending"
agentbridge --db demo.db transfer issue-1 claude codex --note "Run tests"
agentbridge --db demo.db finish issue-1 codex --note "Reviewed"
agentbridge --db demo.db events issue-1
```

A handoff prints a JSON record; transfer changes task ownership. Neither sends the record to a model automatically.

```sh
python -m unittest discover -v
python benchmark_context.py
```

## Measure and contribute

The benchmark generates deliberately repetitive synthetic input and reports raw input/output bytes and elapsed time. This establishes deduplication behavior, not real token savings or provider speedups. See [benchmark methodology](docs/benchmarks.md).

See [quickstart](docs/quickstart.md), [adapter guidance](docs/adapters.md), [contribution guidelines](CONTRIBUTING.md), [security](SECURITY.md) and [roadmap](docs/roadmap.md).

## Status and limitations

Early MVP; not a multi-tenant security boundary or autonomous agent scheduler. Agent labels are not identities, the database and its events are not encrypted or tamper-proof, and task recovery is explicit rather than lease-based. Store no secrets in notes, memory, CLI arguments or handoffs. Budgeting measures context bytes, not the full serialized prompt or model tokens. Usage entries are supplied by the caller, not automatically collected. Live provider compatibility and real-world efficiency are not yet established. The runner inherits provider permissions and does not enforce isolation or prevent billing. Run it only in a trusted disposable workspace.

Apache-2.0 licensed.

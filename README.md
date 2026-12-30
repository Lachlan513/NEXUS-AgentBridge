# NEXUS AgentBridge

[![Tests](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/workflows/test.yml/badge.svg)](https://github.com/Lachlan513/NEXUS-AgentBridge/actions/workflows/test.yml)

[![PyPI](https://img.shields.io/pypi/v/nexus-agentbridge?include_prereleases)](https://pypi.org/project/nexus-agentbridge/)

A lightweight, local-first coordination layer for developers using more than one AI coding agent. Keep work ownership, handoff context and project decisions in one SQLite database instead of reconstructing session state from scratch.

## Try a complete workflow

From a clone or checked-out source archive, with Python 3.10+ and Git installed:

```sh
python -m pip install .
python examples/git_review_demo.py --object-format sha1
python examples/git_review_demo.py --object-format sha256
```

The demo creates a disposable Git repository, runs real local unit-test processes, transfers a revision-bound checkpoint and demonstrates stale-owner rejection and a dirty-worktree review block. It does not invoke an AI provider or touch an existing project. This is a controlled toy workload, not evidence of independent ecosystem adoption. SHA-256 requires a Git version with object-format support.

## Project origins

AgentBridge is a newly public, standalone implementation of general collaboration patterns used in the larger private NEXUS development project. It grew from the need to coordinate separate AI coding sessions, preserve task ownership, and exchange exact-revision test evidence without repeatedly rebuilding context. The private NEXUS collaboration records predate this public repository; the standalone source code and public history are new. No private source, history, infrastructure configuration or credentials were copied into this repository. See [project origin and scope](docs/project-origin.md).

## What works today

- Atomic task claims, transfers, releases and completion; simultaneous claims have a single winner.
- Recoverable task leases with TTLs, renewal and generation fencing; stale workers cannot mutate a reclaimed lease through the current ledger API.
- Task event history and recovery notes, persistent namespaced memory.
- Portable JSON handoff records with exact-string deduplication and UTF-8 byte budgets.
- Revision-bound checkpoints: SHA-1/SHA-256 Git snapshot inspection, structured check reports, full serialized byte budgets, integrity validation and fail-closed review readiness policy.
- Caller-supplied token count accounting, grouped by agent and source.
- Experimental Claude Code and Codex CLI adapters with explicit opt-in execution, timeouts and dry-run previews.
- Durable checkpoint inbox: atomic ownership transfer, generation-bound delivery and idempotent retries.
- Local database backups, deduplicated usage imports, and offline executable availability checks.
- Installable Python CLI, offline three-agent integration example, unit tests and a reproducible synthetic context benchmark.

The core has no third-party runtime dependencies and no network calls. A provider CLI is invoked only when explicitly requested.

## Install from PyPI

The experimental prerelease is available on [PyPI](https://pypi.org/project/nexus-agentbridge/). Use a clean virtual environment:

```sh
python -m pip install nexus-agentbridge==0.3.0a1
agentbridge --help
agentbridge-admin doctor
```

The maintainer verified installation and these commands on macOS with Python 3.14.3. This is a smoke test, not independent adoption or live provider validation.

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

## Recover an interrupted task

```sh
agentbridge --db demo.db lease-claim review-42 claude --ttl 300
agentbridge --db demo.db lease-transfer review-42 claude 1 codex --note "Review change"
agentbridge --db demo.db lease-finish review-42 codex 2
agentbridge --db demo.db status
```

Example assumes a fresh task. Always use the generation returned by the command. See [leases](docs/leases.md) for expiry, recovery and upgrade requirements; upgrade all clients before using leases. The ledger cannot stop external file modifications by an expired process.

## Revision-bound handoffs

```sh
agentbridge-checkpoint git-snapshot .
agentbridge-checkpoint create < examples/checkpoint.json > checkpoint.json
agentbridge-checkpoint verify < checkpoint.json
```

The example is fictional. Replace its placeholder revision with an exact commit, and supply truthful check reports. See [checkpoint protocol](docs/checkpoints.md). The digest detects changes but is not a signature.

## Coordinate three agents without a model call

```sh
python examples/three_agent_demo.py
agentbridge-admin doctor
```

Use [integration instructions](docs/integrations.md) to deliver revision-bound checkpoints atomically between independently running Claude Code, Codex and local agents. [Local maintenance](docs/maintenance.md) covers backups and normalized usage imports. All example outcomes are synthetic, not live model benchmarks.

## Measure and contribute

The benchmark generates deliberately repetitive synthetic input and reports raw input/output bytes and elapsed time. This establishes deduplication behavior, not real token savings or provider speedups. See [benchmark methodology](docs/benchmarks.md).

See [architecture](docs/architecture.md), [quickstart](docs/quickstart.md), [adapter guidance](docs/adapters.md), [contribution guidelines](CONTRIBUTING.md), [security](SECURITY.md) and [roadmap](docs/roadmap.md).

## Status and limitations

Early MVP; not a multi-tenant security boundary or autonomous agent scheduler. Agent labels are not identities, the database and its events are not encrypted or tamper-proof, and lease recovery is cooperative and callers must stop expired worker side effects; old clients must be upgraded before using the lease table. Store no secrets in notes, memory, CLI arguments or handoffs. The checkpoint budget bounds the serialized envelope; it does not measure model tokens or a complete provider prompt. Usage entries are supplied by the caller, not automatically collected. Live provider compatibility and real-world efficiency are not yet established. The runner inherits provider permissions and does not enforce isolation or prevent billing. Run it only in a trusted disposable workspace.

Apache-2.0 licensed. Experimental version 0.3.0a1; source and wheel installation are supported. [Release instructions](docs/releasing.md) describe opt-in PyPI publishing; the first prerelease has been published and installation verified by the maintainer.
